import { useEffect, useRef, useState } from "react";
import {
  CircleMarker,
  Polygon,
  Polyline,
  Pane,
  useMap,
  useMapEvents,
} from "react-leaflet";
import { DomEvent, LatLngLiteral, LatLngTuple } from "leaflet";
import {
  bridgeCall,
  DestinationBridge,
  DestinationPreviewController,
  RoutePreview,
} from "./bridge";
import "../liberationmap/LiberationMap.css";
import "./GroundDestinationMap.css";

// Picks a ground movement destination on the main map (dcs-escalation #576, #578,
// #801; LGPL-3.0). The campaign answers every hover with the same route preview the
// Move window shows, and a click only fills the point in: nothing is dispatched.
interface Origin {
  origin: LatLngLiteral;
  name: string;
  // Land rings of the movement map; the even-odd fill shades water and ice.
  movement_mask?: LatLngTuple[][];
}

const METERS_PER_MILE = 1609.344;
const miles = (m?: number) => ((m ?? 0) / METERS_PER_MILE).toFixed(0);

export function DestinationInteraction({
  bridge,
  origin,
}: {
  bridge: DestinationBridge;
  origin: Origin;
}) {
  const map = useMap();
  const [at, setAt] = useState<LatLngLiteral | null>(null);
  const [preview, setPreview] = useState<RoutePreview | null>(null);
  const [pending, setPending] = useState(false);
  const controller = useRef<DestinationPreviewController>();
  const banner = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const center = map.getCenter();
    const zoom = map.getZoom();
    const doubleClickZoom = map.doubleClickZoom.enabled();
    const container = map.getContainer();
    map.stop();
    map.closePopup();
    container.classList.add("ground-destination-map");
    map.doubleClickZoom.disable();
    map.setView(origin.origin, Math.max(zoom, 10), { animate: false });
    bridge.ready();
    return () => {
      container.classList.remove("ground-destination-map");
      map.stop();
      map.setView(center, zoom, { animate: false });
      if (doubleClickZoom) map.doubleClickZoom.enable();
    };
  }, [map, bridge, origin]);

  useEffect(() => {
    if (banner.current) {
      DomEvent.disableClickPropagation(banner.current);
      DomEvent.disableScrollPropagation(banner.current);
    }
  }, []);

  useEffect(() => {
    const instance = new DestinationPreviewController(
      bridge,
      (position) => {
        setAt(position);
        setPending(true);
      },
      (result) => {
        setPreview(result);
        setPending(false);
      },
    );
    controller.current = instance;
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopImmediatePropagation();
        bridge.dismiss();
      } else if (event.key === "Enter" || event.key === " ") {
        if (
          !(
            event.target instanceof Element &&
            event.target.closest(".gd-banner")
          )
        ) {
          // Marker keyboard activation must not open normal campaign dialogs.
          event.preventDefault();
          event.stopImmediatePropagation();
        }
      } else if (
        ![
          "Tab",
          "+",
          "-",
          "=",
          "ArrowUp",
          "ArrowDown",
          "ArrowLeft",
          "ArrowRight",
        ].includes(event.key)
      ) {
        // Normal layers remain mounted. Do not let their edit shortcuts run.
        event.stopImmediatePropagation();
      }
    };
    window.addEventListener("keydown", escape, true);
    return () => {
      instance.dispose();
      window.removeEventListener("keydown", escape, true);
    };
  }, [bridge]);

  const status = !at
    ? "idle"
    : pending
      ? "pending"
      : preview?.valid
        ? "valid"
        : "invalid";
  useEffect(() => {
    const container = map.getContainer();
    container.dataset.destinationStatus = status;
    return () => {
      delete container.dataset.destinationStatus;
    };
  }, [map, status]);

  useMapEvents({
    mousemove: (event) => {
      const target = event.originalEvent.target;
      if (
        target instanceof Element &&
        target.closest(".gd-banner, .leaflet-control")
      )
        return;
      const position = {
        lat: event.latlng.lat,
        lng: event.latlng.lng,
      };
      controller.current?.move(position);
    },
    click: (event) => {
      const position = {
        lat: event.latlng.lat,
        lng: event.latlng.lng,
      };
      controller.current?.pick(position);
    },
    mouseout: (event) => {
      const related = event.originalEvent.relatedTarget;
      if (related instanceof Node && map.getContainer().contains(related))
        return;
      controller.current?.leave();
      setAt(null);
      setPreview(null);
      setPending(false);
    },
  });

  return (
    <>
      <div ref={banner} className="gd-banner" role="status" aria-live="polite">
        <strong>Choose where the column drives, then click</strong>
        <button className="gd-cancel" onClick={() => bridge.dismiss()}>
          Cancel
        </button>
        <div className="gd-source">
          From {origin.name}. Picking a point does not send anything.
        </div>
        {!at ? (
          <div>Move the cursor to preview a route. Escape to cancel.</div>
        ) : pending ? (
          <div>Checking route…</div>
        ) : preview?.valid ? (
          <div>
            Road {miles(preview.road_distance_m)} mi, off-road{" "}
            {miles(preview.offroad_distance_m)} mi; about{" "}
            {preview.arrival_in_turns} turn(s)
            <div className="gd-valid">Click to use this point</div>
          </div>
        ) : (
          <div className="gd-error">{preview?.error ?? "No route there"}</div>
        )}
      </div>
      {origin.movement_mask && (
        <Polygon
          positions={origin.movement_mask}
          interactive={false}
          pathOptions={{
            stroke: false,
            fillColor: "#303030",
            fillOpacity: 0.6,
            fillRule: "evenodd",
          }}
        />
      )}
      <Pane
        name="ground-destination-route"
        style={{ zIndex: 640, pointerEvents: "none" }}
      >
        <CircleMarker
          center={origin.origin}
          radius={12}
          interactive={false}
          pathOptions={{ color: "#ffffff", weight: 3, fillOpacity: 0 }}
        />
        {at && (
          <CircleMarker
            center={at}
            radius={6}
            interactive={false}
            pathOptions={{
              color: status === "invalid" ? "#ff6b6b" : "#ffdc61",
              fillOpacity: 0.8,
            }}
          />
        )}
        {preview?.valid &&
          preview.segments?.map((segment, index) => (
            <Polyline
              key={index}
              positions={[segment.start, segment.end]}
              interactive={false}
              pathOptions={{
                color: segment.on_road ? "#ffdc61" : "#4bd9ed",
                weight: 5,
                opacity: pending ? 0.45 : 1,
                dashArray: segment.on_road ? undefined : "8 6",
              }}
            />
          ))}
      </Pane>
    </>
  );
}

export default function GroundDestinationMode({
  onActiveChange,
}: {
  onActiveChange: (active: boolean) => void;
}) {
  const [ready, setReady] = useState<{
    id: string;
    bridge: DestinationBridge;
    origin: Origin;
  } | null>(null);
  useEffect(() => {
    let active = true;
    let current: { id: string; bridge: DestinationBridge } | null = null;
    const connect = async (event: Event) => {
      const session = (event as CustomEvent).detail as {
        id: string;
        bridge: DestinationBridge;
      };
      current = session;
      setReady(null);
      onActiveChange(true);
      try {
        const origin = await bridgeCall<Origin>((done) =>
          session.bridge.initial(done),
        );
        if (active && current === session) {
          setReady({ ...session, origin });
          onActiveChange(true);
        }
      } catch (error) {
        if (active && current === session) {
          console.error("Cannot start destination selection", error);
          session.bridge.dismiss();
        }
      }
    };
    const end = (event: Event) => {
      if ((event as CustomEvent).detail.id !== current?.id) return;
      current = null;
      setReady(null);
      onActiveChange(false);
    };
    window.addEventListener("ground-destination-start", connect);
    window.addEventListener("ground-destination-end", end);
    window.groundDestinationModeReady = true;
    return () => {
      active = false;
      window.groundDestinationModeReady = false;
      window.removeEventListener("ground-destination-start", connect);
      window.removeEventListener("ground-destination-end", end);
      current?.bridge.dismiss();
    };
  }, [onActiveChange]);
  return ready ? <DestinationInteraction key={ready.id} {...ready} /> : null;
}
