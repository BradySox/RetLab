from __future__ import annotations

import logging
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Iterator, Optional
from uuid import UUID

from game.data.units import UnitClass
from game.dcs.groundunittype import GroundUnitType
from game.theater.iadsnetwork.iadsrole import IadsRole
from game.theater.theatergroundobject import (
    IadsBuildingGroundObject,
    IadsGroundObject,
    NavalGroundObject,
    TheaterGroundObject,
)
from game.theater.theatergroup import IadsGroundGroup
from game.theater.player import Player

if TYPE_CHECKING:
    from game.game import Game
    from game.sim import GameUpdateEvents


class IadsNetworkException(Exception):
    pass


def brings_its_own_power(site: TheaterGroundObject) -> bool:
    """Whether a live generator (``UnitClass.POWER``) stands anywhere on the site.

    Asked when the mission is written, not when the network is built: kill the
    generator and the site is back on the grid next mission. From
    juanjux/dcs-escalation (LGPL-3.0); RetLab reads every group of the site, so the
    §85 diesels in a support group count.
    """
    return any(
        unit.alive
        and unit.unit_type is not None
        and unit.unit_type.unit_class is UnitClass.POWER
        for unit in site.units
    )


@dataclass
class IadsNode:
    """An IADS node exported for the mission Lua data table by the luagenerator.

    Engine-agnostic by name: it carries the DCS group/unit name, owning player,
    IADS role, per-unit properties, and the connection graph. The Skynet
    emitter consumes it today; any other engine's emitter would consume the same shape.
    ``SkynetNode`` remains as a backwards-compatible alias.
    """

    dcs_name: str
    player: Player
    iads_role: IadsRole
    properties: dict[str, str] = field(default_factory=dict)
    connections: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))

    @staticmethod
    def dcs_name_for_group(group: IadsGroundGroup) -> str:
        if group.iads_role in [
            IadsRole.EWR,
            IadsRole.COMMAND_CENTER,
            IadsRole.CONNECTION_NODE,
            IadsRole.POWER_SOURCE,
        ]:
            # Use UnitName for EWR, CommandCenter, Comms, Power
            for unit in group.units:
                # Check for alive units in the group
                if unit.alive:
                    return unit.unit_name
            if group.units[0].is_static:
                # Statics will be placed as dead unit
                return group.units[0].unit_name
            # If no alive unit is available and not static raise error
            raise IadsNetworkException(f"{group.name} has no skynet usable units")
        else:
            # Use the GroupName for SAMs, SAMAsEWR and PDs
            return group.group_name

    @classmethod
    def from_group(cls, group: IadsGroundGroup) -> IadsNode:
        node = cls(
            cls.dcs_name_for_group(group),
            group.ground_object.coalition.player,
            group.iads_role,
        )
        unit_type = group.units[0].unit_type
        if unit_type is not None and isinstance(unit_type, GroundUnitType):
            node.properties = unit_type.iads_properties.to_dict()
        return node


#: Backwards-compatible alias. Prefer ``IadsNode`` in new code.
SkynetNode = IadsNode


FLAK_CLASSES = frozenset({UnitClass.AAA, UnitClass.AAA_RADAR})


def is_gun_radar_group(group: IadsGroundGroup) -> bool:
    """A flak group: the KS-19's SON-9 Fire Can, a Shilka, a Gepard, any gun site.

    It stays out of the network: a gun radar tracks one target for its own guns and
    fed no SAM regiment (DM call 2026-11-28). A Shilka 0.8 NM from an SA-2 became
    its Skynet parent and held it dark all mission (2026-12-12, DM call: take them
    out too). Radarless guns reported nothing anyway.
    """
    if group.iads_role is not IadsRole.EWR:
        return False
    for unit in group.units:
        unit_type = getattr(unit, "unit_type", None)
        if unit_type is not None and unit_type.unit_class in FLAK_CLASSES:
            return True
    return False


class IadsNetworkNode:
    """IadsNetworkNode which particicpates to the IADS Network and has connections to Power Sources, Comms or Point Defenses. A network node can be a SAM System, EWR or Command Center"""

    def __init__(self, group: IadsGroundGroup) -> None:
        self.group = group
        self.connections: dict[UUID, IadsGroundGroup] = {}

    def __str__(self) -> str:
        return self.group.group_name

    def add_connection_for_tgo(self, tgo: TheaterGroundObject) -> None:
        """Add all possible connections for the given TGO to the node"""
        for group in tgo.groups:
            if (
                isinstance(group, IadsGroundGroup)
                and group.iads_role.participate
                and not is_gun_radar_group(group)
            ):
                self.add_connection_for_group(group)

    def add_connection_for_group(self, group: IadsGroundGroup) -> None:
        """Add connection for the given GroundGroup with unique ID"""
        self.connections[uuid.uuid4()] = group


def is_bypassed_power_link(node: IadsNetworkNode, connection: IadsGroundGroup) -> bool:
    """A power-station link the site does not need while its own generator runs."""
    return connection.iads_role is IadsRole.POWER_SOURCE and brings_its_own_power(
        node.group.ground_object
    )


class IadsNetwork:
    """IADS Network consisting of multiple Network nodes and connections. The Network represents all possible connections of ground objects regardless if a tgo is under control of red or blue. The network can run in either advanced or basic mode. The advanced network can be created by a given configuration in the campaign yaml or computed by Range. The basic mode is a fallback mode which does not use Comms, Power or Command Centers. The network will be used to visualize all connections at the map and for creating the needed Lua data for the skynet plugin"""

    def __init__(
        self, advanced: bool, iads_data: list[str | dict[str, list[str]]]
    ) -> None:
        self.advanced_iads = advanced
        self.ground_objects: dict[str, TheaterGroundObject] = {}
        self.nodes: list[IadsNetworkNode] = []
        self.iads_config: dict[str, list[str]] = defaultdict(list)

        # Load Iads config from the campaign data
        for element in iads_data:
            if isinstance(element, str):
                self.iads_config[element] = []
            elif isinstance(element, dict):
                for iads_node, iads_connections in element.items():
                    self.iads_config[iads_node] = iads_connections
            else:
                raise RuntimeError("Invalid iads_config in campaign")

    def iads_nodes(self, game: Game) -> list[IadsNode]:
        """Export every live, in-range IADS node with its connection graph.

        Engine-agnostic: the returned :class:`IadsNode` list is the single
        source the mission Lua emitter (Skynet) builds from.
        Connection keys use ``IadsRole.skynet_value`` because the current Lua
        consumer is Skynet; that is the one named seam to revisit per engine.
        """
        nodes: list[IadsNode] = []
        for node in self.nodes:
            if game.iads_considerate_culling(node.group.ground_object):
                # Skip culled ground objects
                continue
            # §131: a battery packed for the road is off the network until it arrives.
            if getattr(node.group.ground_object, "in_transit", False):
                continue
            # A save built before 2026-11-28 still holds its KS-19 sites as nodes.
            if is_gun_radar_group(node.group):
                continue

            # A destroyed C2 node must STAY in the exported graph. The runtime reads
            # each SAM's comms/power dependency (and the coalition's command-centre
            # list) from what is emitted here, so dropping a dead node dropped the
            # dependency with it: the SAMs behind a bombed power station came back
            # fully operational on the next turn, and killing every command centre
            # handed the coalition perfect command instead of decapitating it. A dead
            # SAM/EWR node is still dropped -- that one must not be built at all.
            all_dead = not any([x.alive for x in node.group.units])
            if all_dead and not node.group.iads_role.is_c2:
                continue

            # IadsNode.from_group(node.group) may raise an exception
            #  (originating from IadsNode.dcs_name_for_group)
            # but if it does, we want to know because it's supposed to be impossible afaict
            try:
                iads_node = IadsNode.from_group(node.group)
            except IadsNetworkException:
                # Only reachable for an all-dead non-static C2 group, which has no
                # name left to reference. Nothing downstream can watch it.
                continue
            for connection in node.connections.values():
                # Skynet reads an empty power list as powered, so leaving the link
                # out is the whole feature; the link itself stays in the network.
                if is_bypassed_power_link(node, connection):
                    continue
                if getattr(connection.ground_object, "in_transit", False):
                    continue
                if is_gun_radar_group(connection):
                    continue
                if (
                    not any([x.alive for x in connection.units])
                    and not connection.iads_role.is_c2
                ):
                    continue
                if connection.ground_object.is_friendly(
                    iads_node.player
                ) and not game.iads_considerate_culling(connection.ground_object):
                    try:
                        connection_name = IadsNode.dcs_name_for_group(connection)
                    except IadsNetworkException:
                        continue
                    iads_node.connections[connection.iads_role.skynet_value].append(
                        connection_name
                    )
            nodes.append(iads_node)
        return nodes

    def dead_c2_names(self, game: Game) -> dict[Player, list[str]]:
        """Names of the C2 nodes that are already destroyed, per owning player.

        The runtime cannot work this out for itself for every node: a placed static
        spawns dead and answers ``isExist() == false``, but many C2 nodes are
        destructible *scenery*, which ``StaticObject.getByName`` never finds and which
        only appears in this mission's ``dead_events``. A node killed on an earlier
        turn is in neither, so the campaign has to say so explicitly.
        """
        dead: dict[Player, list[str]] = defaultdict(list)
        for node in self.nodes:
            if not node.group.iads_role.is_c2:
                continue
            if any(x.alive for x in node.group.units):
                continue
            if game.iads_considerate_culling(node.group.ground_object):
                continue
            try:
                name = IadsNode.dcs_name_for_group(node.group)
            except IadsNetworkException:
                continue
            dead[node.group.ground_object.coalition.player].append(name)
        return dead

    def _update_iads_comms_and_power(
        self, tgo: TheaterGroundObject, events: GameUpdateEvents
    ) -> None:
        assert self.advanced_iads, "_update_iads_comms_and_power requires advanced IADS"
        is_comm_or_power = IadsRole.for_category(tgo.category).is_comms_or_power
        assert is_comm_or_power, "Invalid TGO was given for _update_iads_building"

        """ 
        Delete/Update connections to the comm tower/power station
        If this function is called, it should imply only 2 possibilities (unless I missed one):
            1) A capture event occurred, thus the building now belongs to the capturing team
                => All connections to this building are to the enemy, thus delete them
                 (mind that no new connections could have been formed since all TGOs were depopulated)
            2) The building was destroyed during a mission
                => In this case we don't need to delete the connections
                    instead we just update the nodes that connect to this building
                    because those connections are still coming from friendly TGOs
        Given the above, we should be able to use the following implications:
            If the building is friendly compared to the node that we're checking
                => Building was destroyed during mission
                => Update nodes that connect to this building
            Otherwise if the building is not friendly compared to the node we're checking
                => Capture event occurred
                => Delete all connections to this building

        TODO: clean up the code below by wrapping comm towers and power stations
                preferably in a class like IadsNetworkNode, keeping a reference to connected nodes
        """
        for node in self.nodes:
            to_delete = []
            for cID in node.connections:
                group = node.connections[cID]
                if group.ground_object is tgo:
                    if self._is_friendly(node, tgo):
                        events.update_iads_node(node)
                    else:
                        to_delete.append(cID)
                        events.delete_iads_connection(cID)
            for cID in to_delete:
                del node.connections[cID]
        if not self.iads_config:
            self._update_network(tgo, events)

    def update_tgo(self, tgo: TheaterGroundObject, events: GameUpdateEvents) -> None:
        """Update the IADS Network for the given TGO"""
        if self.advanced_iads and IadsRole.for_category(tgo.category).is_comms_or_power:
            return self._update_iads_comms_and_power(tgo, events)
        # Remove existing nodes for the given tgo (from a copy: removing from the
        # list being iterated skipped the node after each removal).
        for cn in [n for n in self.nodes if n.group.ground_object == tgo]:
            self.nodes.remove(cn)
            for cID in cn.connections:
                events.delete_iads_connection(cID)

        node = self.node_for_tgo(tgo)
        if node is None:
            # Not participating
            return
        events.update_iads_node(node)
        if self.advanced_iads:
            # §131: a battery that moved is wired by range where it now stands.
            if tgo.original_name in self.iads_config and not getattr(
                tgo, "relocated", False
            ):
                self._add_connections_from_config(node)
            elif not self.iads_config or self._belongs_in_the_network(tgo):
                # A site the config never named was range-wired when it joined;
                # rebuilt from the config it came back with no grid at all.
                self._make_advanced_connections_by_range(node)

    def node_for_group(self, group: IadsGroundGroup) -> IadsNetworkNode:
        """Get existing node from the iads network or create a new node"""
        for cn in self.nodes:
            if cn.group == group:
                return cn

        node = IadsNetworkNode(group)
        self.nodes.append(node)
        return node

    def node_for_tgo(self, tgo: TheaterGroundObject) -> Optional[IadsNetworkNode]:
        """Get existing node from the iads network or create a new node"""
        for cn in self.nodes:
            if cn.group.ground_object == tgo:
                return cn

        # Create new connection_node if none exists
        node: Optional[IadsNetworkNode] = None
        for group in tgo.groups:
            # TODO Cleanup
            if isinstance(group, IadsGroundGroup) and group.alive_units() > 0:
                # The first IadsGroundGroup is always the primary Group
                if (
                    not node
                    and group.iads_role.participate
                    and not is_gun_radar_group(group)
                ):
                    # Primary Node
                    node = self.node_for_group(group)
                elif node and group.iads_role == IadsRole.POINT_DEFENSE:
                    # Point Defense Node for this TGO
                    node.add_connection_for_group(group)

        if node is None:
            logging.debug(f"TGO {tgo.name} not participating to IADS")
        return node

    def initialize_network(self, ground_objects: Iterator[TheaterGroundObject]) -> None:
        """Initialize the IADS network in advanced or basic mode depending on the campaign"""
        for tgo in ground_objects:
            self.ground_objects[tgo.original_name] = tgo
        if self.advanced_iads:
            # Advanced mode
            if self.iads_config:
                # Load from Configuration File
                self.initialize_network_from_config()
            else:
                # Load from Range
                self.initialize_network_from_range()

        # basic mode if no advanced iads support or network init created no connections
        if not self.nodes:
            self.initialize_basic_iads()

    def initialize_basic_iads(self) -> None:
        """Initialize the IADS Network in basic mode (SAM & EWR only)"""
        for go in self.ground_objects.values():
            if isinstance(go, IadsGroundObject):
                self.node_for_tgo(go)

    def initialize_network_from_config(self) -> None:
        """Initialize the IADS Network from a configuration"""
        for primary_node in self.iads_config.keys():
            warning_msg = (
                f"IADS: No ground object found for {primary_node}."
                f" This can be normal behaviour."
            )
            if primary_node in self.ground_objects:
                node = self.node_for_tgo(self.ground_objects[primary_node])
            else:
                node = None
                warning_msg = (
                    f"IADS: No ground object found for connection {primary_node}"
                )

            if node is None:
                # Log a warning as this can be normal. Possible case is for example
                # when the campaign request a Long Range SAM but the faction has none
                # available. Therefore the TGO will not get populated at all
                logging.warning(warning_msg)
                continue
            self._add_connections_from_config(node)
        self._enrol_sites_the_config_does_not_name()

    def _enrol_sites_the_config_does_not_name(self) -> None:
        """Bring in the sites the campaign never listed, wired by range.

        Only the keys of ``iads_config`` became nodes, so a site the author did
        not name was outside the network entirely: never exported to Skynet,
        nothing cued it, and bombing the power station beside it changed
        nothing. The author cannot name them all -- an anonymous Ground-N slot
        is filled by the faction long after the campaign was written. The
        config is still honoured exactly; these come after it.
        """
        for go in self.ground_objects.values():
            if go.original_name in self.iads_config:
                continue
            if not self._belongs_in_the_network(go):
                continue
            node = self.node_for_tgo(go)
            if node is None:
                continue
            self._make_advanced_connections_by_range(node)

    def enrol_sites_that_arrived_late(
        self, ground_objects: Iterator[TheaterGroundObject]
    ) -> list[str]:
        """Wire any site that belongs in the network and has no grid link.

        The network is built once, at New Game. A save built before unnamed
        sites were enrolled, or one that gained objectives since, is repaired
        here on load. Idempotent: a node already wired to a comms tower or a
        power station is left alone. Returns the names it wired.
        """
        if not self.advanced_iads:
            return []
        for tgo in ground_objects:
            self.ground_objects.setdefault(tgo.original_name, tgo)
        enrolled = []
        for go in self.ground_objects.values():
            if go.original_name in self.iads_config:
                continue
            if not self._belongs_in_the_network(go):
                continue
            if isinstance(go, NavalGroundObject):
                continue
            node = self.node_for_tgo(go)
            if node is None or self._has_grid(node):
                continue
            self._make_advanced_connections_by_range(node)
            if self._has_grid(node):
                enrolled.append(go.name)
        return enrolled

    def drop_config_entries_not_in(self, written: set[str]) -> list[str]:
        """Remove the empty config entries the campaign never wrote.

        ``iads_config`` is a defaultdict, and reading an unnamed site from it
        inserted an empty entry, so the late-enrol repair took the site as named
        and never wired it. Returns the names dropped.
        """
        stray = [
            name
            for name, connections in self.iads_config.items()
            if not connections and name not in written
        ]
        for name in stray:
            del self.iads_config[name]
        return stray

    def empty_config_entries(self) -> list[str]:
        return [name for name, conns in self.iads_config.items() if not conns]

    @staticmethod
    def _is_ship(node: IadsNetworkNode) -> bool:
        # A ship makes its own power and carries its own radios, and range wiring
        # tied it to a plant ashore wherever it sailed.
        return isinstance(node.group.ground_object, NavalGroundObject)

    def unwire_ships(self) -> list[str]:
        """Take range-wired ships off the shore grid; config-named ships keep theirs.

        Returns the names unwired.
        """
        unwired = []
        for node in self.nodes:
            tgo = node.group.ground_object
            if not self._is_ship(node) or tgo.original_name in self.iads_config:
                continue
            grid = [
                cid
                for cid, group in node.connections.items()
                if group.iads_role.is_comms_or_power
            ]
            for cid in grid:
                del node.connections[cid]
            if grid:
                unwired.append(tgo.name)
        return unwired

    @staticmethod
    def _has_grid(node: IadsNetworkNode) -> bool:
        # Its own point defence does not count: a site that only points at
        # itself is what an unwired one looks like.
        return any(
            group.iads_role.is_comms_or_power for group in node.connections.values()
        )

    @staticmethod
    def _belongs_in_the_network(go: TheaterGroundObject) -> bool:
        """The one test both the config-built and the range-built network apply."""
        if isinstance(go, (IadsGroundObject, NavalGroundObject)):
            return True
        return (
            isinstance(go, IadsBuildingGroundObject)
            and IadsRole.for_category(go.category) == IadsRole.COMMAND_CENTER
        )

    def _add_connections_from_config(self, node: IadsNetworkNode) -> None:
        """Add all connections for the given primary node based on the iads_config"""
        primary_node = node.group.ground_object.original_name
        # .get, not []: the defaultdict would insert an empty entry for a site
        # the config never named.
        connections = self.iads_config.get(primary_node, [])
        for secondary_node in connections:
            try:
                node.add_connection_for_tgo(self.ground_objects[secondary_node])
            except KeyError:
                logging.error(
                    f"IADS: No ground object found for connection {secondary_node}"
                )
                continue

    def initialize_network_from_range(self) -> None:
        """Initialize the IADS Network by range"""
        for go in self.ground_objects.values():
            if self._belongs_in_the_network(go):
                # Set as primary node
                node = self.node_for_tgo(go)
                if node is None:
                    # TGO does not participate to iads network
                    continue
                self._make_advanced_connections_by_range(node)

    def _is_friendly(self, node: IadsNetworkNode, tgo: TheaterGroundObject) -> bool:
        node_friendly = node.group.ground_object.is_friendly(Player.BLUE)
        tgo_friendly = tgo.is_friendly(Player.BLUE)
        return node_friendly == tgo_friendly

    def _update_network(
        self, tgo: TheaterGroundObject, events: GameUpdateEvents
    ) -> None:
        if tgo.is_dead():
            return
        iads_role = IadsRole.for_category(tgo.category)
        if not iads_role.is_comms_or_power:
            return
        for node in self.nodes:
            if self._is_ship(node):
                continue
            dist = node.group.ground_object.position.distance_to_point(tgo.position)
            in_range = dist < iads_role.connection_range.meters
            if in_range and self._is_friendly(node, tgo):
                node.add_connection_for_tgo(tgo)
                events.update_iads_node(node)

    def _make_advanced_connections_by_range(self, node: IadsNetworkNode) -> None:
        if self._is_ship(node):
            return
        tgo = node.group.ground_object
        # Find nearby Power or Connection
        for nearby_go in self.ground_objects.values():
            iads_role = IadsRole.for_category(nearby_go.category)
            if not iads_role.is_comms_or_power or nearby_go == tgo:
                continue
            dist = nearby_go.position.distance_to_point(tgo.position)
            in_range = dist <= iads_role.connection_range.meters
            if in_range and self._is_friendly(node, nearby_go):
                node.add_connection_for_tgo(nearby_go)
