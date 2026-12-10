import { baseApi as api } from "./baseApi";

const injectedRtkApi = api.injectEndpoints({
  endpoints: (build) => ({
    listControlPoints: build.query<
      ListControlPointsApiResponse,
      ListControlPointsApiArg
    >({
      query: () => ({ url: `/control-points/` }),
    }),
    getControlPointById: build.query<
      GetControlPointByIdApiResponse,
      GetControlPointByIdApiArg
    >({
      query: (queryArg) => ({ url: `/control-points/${queryArg.cpId}` }),
    }),
    controlPointDestinationInRange: build.query<
      ControlPointDestinationInRangeApiResponse,
      ControlPointDestinationInRangeApiArg
    >({
      query: (queryArg) => ({
        url: `/control-points/${queryArg.cpId}/destination-in-range`,
        params: { lat: queryArg.lat, lng: queryArg.lng },
      }),
    }),
    setControlPointDestination: build.mutation<
      SetControlPointDestinationApiResponse,
      SetControlPointDestinationApiArg
    >({
      query: (queryArg) => ({
        url: `/control-points/${queryArg.cpId}/destination`,
        method: "PUT",
        body: queryArg.body,
      }),
    }),
    clearControlPointDestination: build.mutation<
      ClearControlPointDestinationApiResponse,
      ClearControlPointDestinationApiArg
    >({
      query: (queryArg) => ({
        url: `/control-points/${queryArg.cpId}/cancel-travel`,
        method: "PUT",
      }),
    }),
    getDebugHoldZones: build.query<
      GetDebugHoldZonesApiResponse,
      GetDebugHoldZonesApiArg
    >({
      query: (queryArg) => ({
        url: `/debug/waypoint-geometries/hold/${queryArg.flightId}`,
      }),
    }),
    getDebugJoinZones: build.query<
      GetDebugJoinZonesApiResponse,
      GetDebugJoinZonesApiArg
    >({
      query: (queryArg) => ({
        url: `/debug/waypoint-geometries/join/${queryArg.flightId}`,
      }),
    }),
    listFlights: build.query<ListFlightsApiResponse, ListFlightsApiArg>({
      query: (queryArg) => ({
        url: `/flights/`,
        params: { with_waypoints: queryArg.withWaypoints },
      }),
    }),
    getFlightById: build.query<GetFlightByIdApiResponse, GetFlightByIdApiArg>({
      query: (queryArg) => ({
        url: `/flights/${queryArg.flightId}`,
        params: { with_waypoints: queryArg.withWaypoints },
      }),
    }),
    getTacticalOverlayForFlight: build.query<
      GetTacticalOverlayForFlightApiResponse,
      GetTacticalOverlayForFlightApiArg
    >({
      query: (queryArg) => ({
        url: `/flights/${queryArg.flightId}/tactical-overlay`,
      }),
    }),
    listFrontLines: build.query<
      ListFrontLinesApiResponse,
      ListFrontLinesApiArg
    >({
      query: () => ({ url: `/front-lines/` }),
    }),
    getFrontLineById: build.query<
      GetFrontLineByIdApiResponse,
      GetFrontLineByIdApiArg
    >({
      query: (queryArg) => ({ url: `/front-lines/${queryArg.frontLineId}` }),
    }),
    getGameState: build.query<GetGameStateApiResponse, GetGameStateApiArg>({
      query: () => ({ url: `/game/` }),
    }),
    getTerrainZones: build.query<
      GetTerrainZonesApiResponse,
      GetTerrainZonesApiArg
    >({
      query: () => ({ url: `/map-zones/terrain` }),
    }),
    listUnculledZones: build.query<
      ListUnculledZonesApiResponse,
      ListUnculledZonesApiArg
    >({
      query: () => ({ url: `/map-zones/unculled` }),
    }),
    getThreatZones: build.query<
      GetThreatZonesApiResponse,
      GetThreatZonesApiArg
    >({
      query: () => ({ url: `/map-zones/threats` }),
    }),
    getNavmesh: build.query<GetNavmeshApiResponse, GetNavmeshApiArg>({
      query: (queryArg) => ({
        url: `/navmesh/`,
        params: { for_player: queryArg.forPlayer },
      }),
    }),
    openNewFrontLinePackageDialog: build.mutation<
      OpenNewFrontLinePackageDialogApiResponse,
      OpenNewFrontLinePackageDialogApiArg
    >({
      query: (queryArg) => ({
        url: `/qt/create-package/front-line/${queryArg.frontLineId}`,
        method: "POST",
      }),
    }),
    openNewSupplyRoutePackageDialog: build.mutation<
      OpenNewSupplyRoutePackageDialogApiResponse,
      OpenNewSupplyRoutePackageDialogApiArg
    >({
      query: (queryArg) => ({
        url: `/qt/create-package/supply-route/${queryArg.routeId}`,
        method: "POST",
      }),
    }),
    openNewTgoPackageDialog: build.mutation<
      OpenNewTgoPackageDialogApiResponse,
      OpenNewTgoPackageDialogApiArg
    >({
      query: (queryArg) => ({
        url: `/qt/create-package/tgo/${queryArg.tgoId}`,
        method: "POST",
      }),
    }),
    openNewDownedPilotPackageDialog: build.mutation<
      OpenNewDownedPilotPackageDialogApiResponse,
      OpenNewDownedPilotPackageDialogApiArg
    >({
      query: (queryArg) => ({
        url: `/qt/create-package/downed-pilot/${queryArg.pilotId}`,
        method: "POST",
      }),
    }),
    openTgoInfoDialog: build.mutation<
      OpenTgoInfoDialogApiResponse,
      OpenTgoInfoDialogApiArg
    >({
      query: (queryArg) => ({
        url: `/qt/info/tgo/${queryArg.tgoId}`,
        method: "POST",
      }),
    }),
    openNewControlPointPackageDialog: build.mutation<
      OpenNewControlPointPackageDialogApiResponse,
      OpenNewControlPointPackageDialogApiArg
    >({
      query: (queryArg) => ({
        url: `/qt/create-package/control-point/${queryArg.cpId}`,
        method: "POST",
      }),
    }),
    openNewSearchAreaPackageDialog: build.mutation<
      OpenNewSearchAreaPackageDialogApiResponse,
      OpenNewSearchAreaPackageDialogApiArg
    >({
      query: (queryArg) => ({
        url: `/qt/create-package/search-area`,
        method: "POST",
        body: queryArg,
      }),
    }),
    openControlPointInfoDialog: build.mutation<
      OpenControlPointInfoDialogApiResponse,
      OpenControlPointInfoDialogApiArg
    >({
      query: (queryArg) => ({
        url: `/qt/info/control-point/${queryArg.cpId}`,
        method: "POST",
      }),
    }),
    selectFlight: build.mutation<
      SelectFlightApiResponse,
      SelectFlightApiArg
    >({
      query: (queryArg) => ({
        url: `/qt/select-flight/${queryArg.flightId}`,
        method: "POST",
      }),
    }),
    listSupplyRoutes: build.query<
      ListSupplyRoutesApiResponse,
      ListSupplyRoutesApiArg
    >({
      query: () => ({ url: `/supply-routes/` }),
    }),
    listDownedPilots: build.query<
      ListDownedPilotsApiResponse,
      ListDownedPilotsApiArg
    >({
      query: () => ({ url: `/downed-pilots/` }),
    }),
    getDownedPilotById: build.query<
      GetDownedPilotByIdApiResponse,
      GetDownedPilotByIdApiArg
    >({
      query: (queryArg) => ({ url: `/downed-pilots/${queryArg.pilotId}` }),
    }),
    listTgos: build.query<ListTgosApiResponse, ListTgosApiArg>({
      query: () => ({ url: `/tgos/` }),
    }),
    getTgoById: build.query<GetTgoByIdApiResponse, GetTgoByIdApiArg>({
      query: (queryArg) => ({ url: `/tgos/${queryArg.tgoId}` }),
    }),
    tgoDestinationInRange: build.query<
      TgoDestinationInRangeApiResponse,
      TgoDestinationInRangeApiArg
    >({
      query: (queryArg) => ({
        url: `/tgos/${queryArg.tgoId}/destination-in-range`,
        params: { lat: queryArg.lat, lng: queryArg.lng },
      }),
    }),
    setTgoDestination: build.mutation<
      SetTgoDestinationApiResponse,
      SetTgoDestinationApiArg
    >({
      query: (queryArg) => ({
        url: `/tgos/${queryArg.tgoId}/destination`,
        method: "PUT",
        body: queryArg.body,
      }),
    }),
    clearTgoDestination: build.mutation<
      ClearTgoDestinationApiResponse,
      ClearTgoDestinationApiArg
    >({
      query: (queryArg) => ({
        url: `/tgos/${queryArg.tgoId}/cancel-travel`,
        method: "PUT",
      }),
    }),
    listAllWaypointsForFlight: build.query<
      ListAllWaypointsForFlightApiResponse,
      ListAllWaypointsForFlightApiArg
    >({
      query: (queryArg) => ({ url: `/waypoints/${queryArg.flightId}` }),
    }),
    setWaypointPosition: build.mutation<
      SetWaypointPositionApiResponse,
      SetWaypointPositionApiArg
    >({
      query: (queryArg) => ({
        url: `/waypoints/${queryArg.flightId}/${queryArg.waypointIdx}/position`,
        method: "POST",
        body: queryArg.leafletPoint,
      }),
    }),
    insertWaypoint: build.mutation<
      InsertWaypointApiResponse,
      InsertWaypointApiArg
    >({
      query: (queryArg) => ({
        url: `/waypoints/${queryArg.flightId}/insert`,
        method: "POST",
        body: queryArg.leafletPoint,
      }),
    }),
    deleteWaypoint: build.mutation<
      DeleteWaypointApiResponse,
      DeleteWaypointApiArg
    >({
      query: (queryArg) => ({
        url: `/waypoints/${queryArg.flightId}/${queryArg.waypointIdx}`,
        method: "DELETE",
      }),
    }),
    getIadsNetwork: build.query<
      GetIadsNetworkApiResponse,
      GetIadsNetworkApiArg
    >({
      query: () => ({ url: `/iads-network/` }),
    }),
    getIadsConnectionsForTgo: build.query<
      GetIadsConnectionsForTgoApiResponse,
      GetIadsConnectionsForTgoApiArg
    >({
      query: (queryArg) => ({ url: `/iads-network/for-tgo/${queryArg.tgoId}` }),
    }),
  }),
  overrideExisting: false,
});
export { injectedRtkApi as _liberationApi };
export type ListControlPointsApiResponse =
  /** status 200 Successful Response */ ControlPoint[];
export type ListControlPointsApiArg = void;
export type GetControlPointByIdApiResponse =
  /** status 200 Successful Response */ ControlPoint;
export type GetControlPointByIdApiArg = {
  cpId: string;
};
export type ControlPointDestinationInRangeApiResponse =
  /** status 200 Successful Response */ boolean;
export type ControlPointDestinationInRangeApiArg = {
  cpId: string;
  lat: number;
  lng: number;
};
export type SetControlPointDestinationApiResponse =
  /** status 204 Successful Response */ undefined;
export type SetControlPointDestinationApiArg = {
  cpId: string;
  body: LatLng;
};
export type ClearControlPointDestinationApiResponse =
  /** status 204 Successful Response */ undefined;
export type ClearControlPointDestinationApiArg = {
  cpId: string;
};
export type GetDebugHoldZonesApiResponse =
  /** status 200 Successful Response */ HoldZones;
export type GetDebugHoldZonesApiArg = {
  flightId: string;
};
export type GetDebugJoinZonesApiResponse =
  /** status 200 Successful Response */ JoinZones;
export type GetDebugJoinZonesApiArg = {
  flightId: string;
};
export type ListFlightsApiResponse =
  /** status 200 Successful Response */ Flight[];
export type ListFlightsApiArg = {
  withWaypoints?: boolean;
};
export type GetFlightByIdApiResponse =
  /** status 200 Successful Response */ Flight;
export type GetFlightByIdApiArg = {
  flightId: string;
  withWaypoints?: boolean;
};
export type GetTacticalOverlayForFlightApiResponse =
  /** status 200 Successful Response */ TacticalOverlay;
export type GetTacticalOverlayForFlightApiArg = {
  flightId: string;
};
export type ListFrontLinesApiResponse =
  /** status 200 Successful Response */ FrontLine[];
export type ListFrontLinesApiArg = void;
export type GetFrontLineByIdApiResponse =
  /** status 200 Successful Response */ FrontLine;
export type GetFrontLineByIdApiArg = {
  frontLineId: string;
};
export type GetGameStateApiResponse =
  /** status 200 Successful Response */ Game;
export type GetGameStateApiArg = void;
export type GetTerrainZonesApiResponse =
  /** status 200 Successful Response */ MapZones;
export type GetTerrainZonesApiArg = void;
export type ListUnculledZonesApiResponse =
  /** status 200 Successful Response */ UnculledZone[];
export type ListUnculledZonesApiArg = void;
export type GetThreatZonesApiResponse =
  /** status 200 Successful Response */ ThreatZoneContainer;
export type GetThreatZonesApiArg = void;
export type GetNavmeshApiResponse =
  /** status 200 Successful Response */ NavMesh;
export type GetNavmeshApiArg = {
  forPlayer: boolean;
};
export type OpenNewFrontLinePackageDialogApiResponse =
  /** status 200 Successful Response */ any;
export type OpenNewFrontLinePackageDialogApiArg = {
  frontLineId: string;
};
export type OpenNewSupplyRoutePackageDialogApiResponse =
  /** status 200 Successful Response */ any;
export type OpenNewSupplyRoutePackageDialogApiArg = {
  routeId: string;
};
export type OpenNewTgoPackageDialogApiResponse =
  /** status 200 Successful Response */ any;
export type OpenNewTgoPackageDialogApiArg = {
  tgoId: string;
};
export type OpenNewDownedPilotPackageDialogApiResponse =
  /** status 200 Successful Response */ any;
export type OpenNewDownedPilotPackageDialogApiArg = {
  pilotId: string;
};
export type OpenTgoInfoDialogApiResponse =
  /** status 200 Successful Response */ any;
export type OpenTgoInfoDialogApiArg = {
  tgoId: string;
};
export type OpenNewControlPointPackageDialogApiResponse =
  /** status 200 Successful Response */ any;
export type OpenNewControlPointPackageDialogApiArg = {
  cpId: string;
};
export type OpenNewSearchAreaPackageDialogApiResponse =
  /** status 200 Successful Response */ any;
export type OpenNewSearchAreaPackageDialogApiArg = {
  role: string;
  lat: number;
  lng: number;
};
export type OpenControlPointInfoDialogApiResponse =
  /** status 200 Successful Response */ any;
export type OpenControlPointInfoDialogApiArg = {
  cpId: string;
};
export type SelectFlightApiResponse =
  /** status 200 Successful Response */ any;
export type SelectFlightApiArg = {
  flightId: string;
};
export type ListSupplyRoutesApiResponse =
  /** status 200 Successful Response */ SupplyRoute[];
export type ListSupplyRoutesApiArg = void;
export type ListDownedPilotsApiResponse =
  /** status 200 Successful Response */ DownedPilot[];
export type ListDownedPilotsApiArg = void;
export type GetDownedPilotByIdApiResponse =
  /** status 200 Successful Response */ DownedPilot;
export type GetDownedPilotByIdApiArg = {
  pilotId: string;
};
export type ListTgosApiResponse = /** status 200 Successful Response */ Tgo[];
export type ListTgosApiArg = void;
export type GetTgoByIdApiResponse = /** status 200 Successful Response */ Tgo;
export type GetTgoByIdApiArg = {
  tgoId: string;
};
export type TgoDestinationInRangeApiResponse =
  /** status 200 Successful Response */ boolean;
export type TgoDestinationInRangeApiArg = {
  tgoId: string;
  lat: number;
  lng: number;
};
export type SetTgoDestinationApiResponse =
  /** status 204 Successful Response */ undefined;
export type SetTgoDestinationApiArg = {
  tgoId: string;
  body: LatLng;
};
export type ClearTgoDestinationApiResponse =
  /** status 204 Successful Response */ undefined;
export type ClearTgoDestinationApiArg = {
  tgoId: string;
};
export type ListAllWaypointsForFlightApiResponse =
  /** status 200 Successful Response */ Waypoint[];
export type ListAllWaypointsForFlightApiArg = {
  flightId: string;
};
export type SetWaypointPositionApiResponse =
  /** status 204 Successful Response */ undefined;
export type SetWaypointPositionApiArg = {
  flightId: string;
  waypointIdx: number;
  leafletPoint: LatLng;
};
export type InsertWaypointApiResponse =
  /** status 204 Successful Response */ undefined;
export type InsertWaypointApiArg = {
  flightId: string;
  leafletPoint: LatLng;
};
export type DeleteWaypointApiResponse =
  /** status 204 Successful Response */ undefined;
export type DeleteWaypointApiArg = {
  flightId: string;
  waypointIdx: number;
};
export type GetIadsNetworkApiResponse =
  /** status 200 Successful Response */ IadsNetwork;
export type GetIadsNetworkApiArg = void;
export type GetIadsConnectionsForTgoApiResponse =
  /** status 200 Successful Response */ IadsConnection[];
export type GetIadsConnectionsForTgoApiArg = {
  tgoId: string;
};
export type LatLng = {
  lat: number;
  lng: number;
};
export type ControlPoint = {
  id: string;
  name: string;
  blue: boolean;
  position: LatLng;
  mobile: boolean;
  destination?: LatLng;
  sidc: string;
  tacan?: string | null;
  atc_frequency?: string | null;
  units: string[];
  threat_ranges: number[];
  detection_ranges: number[];
  supply_status?: string | null;
  region_priority?: string | null;
};
export type ValidationError = {
  loc: (string | number)[];
  msg: string;
  type: string;
};
export type HttpValidationError = {
  detail?: ValidationError[];
};
export type HoldZones = {
  homeBubble: LatLng[][];
  targetBubble: LatLng[][];
  joinBubble: LatLng[][];
  excludedZones: LatLng[][][];
  permissibleZones: LatLng[][][];
  preferredLines: LatLng[][];
};
export type JoinZones = {
  homeBubble: LatLng[][];
  targetBubble: LatLng[][];
  ipBubble: LatLng[][];
  excludedZones: LatLng[][][];
  permissibleZones: LatLng[][][];
  preferredLines: LatLng[][];
};
export type Waypoint = {
  name: string;
  position: LatLng;
  altitude_ft: number;
  altitude_reference: string;
  is_movable: boolean;
  should_mark: boolean;
  include_in_path: boolean;
  timing: string;
  deletable?: boolean;
  package_point?: boolean;
  drag_note?: string;
};
export type Flight = {
  id: string;
  blue: boolean;
  position?: LatLng;
  sidc: string;
  waypoints?: Waypoint[];
  aircraft?: string;
  num_aircraft?: number;
  flight_type?: string;
  callsign?: string | null;
  package_target?: string;
  package_tot?: string;
};
export type FrontMovement = {
  advancing_side: string;
  distance_nm: number;
  toward: string;
  blue_stance?: string | null;
  shaft: LatLng[];
  head: LatLng[];
};
export type FrontLine = {
  id: string;
  extents: LatLng[];
  movement?: FrontMovement | null;
};
export type TacticalReach = {
  polygon: LatLng[][];
  filled: boolean;
};
export type TacticalTarget = {
  position: LatLng;
};
export type TacticalOverlay = {
  reach: TacticalReach[];
  actual_path?: LatLng[];
  targets: TacticalTarget[];
};
export type DownedPilot = {
  id: string;
  name: string;
  squadron: string;
  aircraft: string;
  blue: boolean;
  position: LatLng;
  turns_remaining: number;
  sidc: string;
};
export type AggregateGroundUnitEntry = {
  unit_type: string;
  display_name: string;
  count: number;
};
export type Tgo = {
  id: string;
  name: string;
  control_point_name: string;
  category: string;
  blue: boolean;
  position: LatLng;
  units: string[];
  reserve_units?: string[];
  expected_inventory?: AggregateGroundUnitEntry[];
  unrendered_reserve?: AggregateGroundUnitEntry[];
  in_transit_units?: AggregateGroundUnitEntry[];
  threat_ranges: number[];
  detection_ranges: number[];
  dead: boolean;
  sidc: string;
  task?: [string, string];
  /** False while recon fog hides what is at the site. `task` is then absent. */
  known?: boolean;
  mobile: boolean;
  destination?: LatLng;
};
export type SupplyRoute = {
  id: string;
  points: LatLng[];
  front_active: boolean;
  is_sea: boolean;
  blue: boolean;
  active_transports: string[];
  is_rail?: boolean;
};
export type IadsConnection = {
  id: string;
  points: LatLng[];
  node: string;
  connected: string;
  active: boolean;
  blue: boolean;
  is_power: boolean;
};
export type IadsNetwork = {
  advanced: boolean;
  connections: IadsConnection[];
};
export type ThreatZones = {
  full: LatLng[][][];
  aircraft: LatLng[][][];
  air_defenses: LatLng[][][];
  radar_sams: LatLng[][][];
};
export type ThreatZoneContainer = {
  blue: ThreatZones;
  red: ThreatZones;
};
export type NavMeshPoly = {
  poly: LatLng[][];
  threatened: boolean;
};
export type NavMesh = {
  polys: NavMeshPoly[];
};
export type NavMeshes = {
  blue: NavMesh;
  red: NavMesh;
};
export type UnculledZone = {
  position: LatLng;
  radius: number;
};
export type CampaignEvent = {
  turn: number;
  title: string;
  text: string;
};
export type VictoryCondition = {
  text: string;
  met: boolean;
  defeat: boolean;
};
export type CampaignStatus = {
  campaign_name?: string | null;
  turn: number;
  date: string;
  red_c2?: string | null;
  victory?: VictoryCondition[];
  victory_description?: string | null;
  events?: CampaignEvent[];
  sitrep_turn?: number | null;
  sitrep_lines?: string[];
  hq_requests?: HqRequest[];
};
export type HqRequest = {
  name: string;
  kind: string;
  base: string;
  tier: string;
  turns_left: number;
  why: string;
  position: LatLng;
};
export type NeutralBorder = {
  country: string;
  airfield: string;
  posture: string;
  overflight: boolean;
  floor_ft?: number | null;
  border: LatLng[][];
};
export type Game = {
  control_points: ControlPoint[];
  tgos: Tgo[];
  downed_pilots: DownedPilot[];
  supply_routes: SupplyRoute[];
  front_lines: FrontLine[];
  flights: Flight[];
  iads_network: IadsNetwork;
  threat_zones: ThreatZoneContainer;
  navmeshes: NavMeshes;
  map_center?: LatLng;
  unculled_zones: UnculledZone[];
  map_zones: MapZones;
  campaign_status?: CampaignStatus | null;
  neutral_borders?: NeutralBorder[];
  territory?: Territory;
  sectors?: Sectors;
};
export type Territory = {
  blue: LatLng[][][];
  red: LatLng[][][];
};
export type Sector = {
  name: string;
  owner: string;
  position: LatLng;
};
export type Sectors = {
  edges: LatLng[][];
  sectors: Sector[];
};
export type MapZones = {
  inclusion: LatLng[][][];
  exclusion: LatLng[][][];
  sea: LatLng[][][];
};
export const {
  useListControlPointsQuery,
  useGetControlPointByIdQuery,
  useControlPointDestinationInRangeQuery,
  useSetControlPointDestinationMutation,
  useClearControlPointDestinationMutation,
  useGetDebugHoldZonesQuery,
  useGetDebugJoinZonesQuery,
  useListFlightsQuery,
  useGetFlightByIdQuery,
  useGetTacticalOverlayForFlightQuery,
  useListFrontLinesQuery,
  useGetFrontLineByIdQuery,
  useGetGameStateQuery,
  useGetTerrainZonesQuery,
  useListUnculledZonesQuery,
  useGetThreatZonesQuery,
  useGetNavmeshQuery,
  useOpenNewFrontLinePackageDialogMutation,
  useOpenNewSupplyRoutePackageDialogMutation,
  useOpenNewTgoPackageDialogMutation,
  useOpenNewDownedPilotPackageDialogMutation,
  useOpenTgoInfoDialogMutation,
  useOpenNewControlPointPackageDialogMutation,
  useOpenNewSearchAreaPackageDialogMutation,
  useOpenControlPointInfoDialogMutation,
  useSelectFlightMutation,
  useListSupplyRoutesQuery,
  useListDownedPilotsQuery,
  useGetDownedPilotByIdQuery,
  useListTgosQuery,
  useGetTgoByIdQuery,
  useTgoDestinationInRangeQuery,
  useSetTgoDestinationMutation,
  useClearTgoDestinationMutation,
  useListAllWaypointsForFlightQuery,
  useSetWaypointPositionMutation,
  useInsertWaypointMutation,
  useDeleteWaypointMutation,
  useGetIadsNetworkQuery,
  useGetIadsConnectionsForTgoQuery,
} = injectedRtkApi;
