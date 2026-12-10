// Right-click on bare map: place a Recon or KICAS search box there (upstream #1004).
//
// A right-click that lands on something (a base, a site, a route) belongs to that
// thing; Leaflet still bubbles it to the map, so the target tells the two apart, the
// same test the coordinate picker uses.
import { useOpenNewSearchAreaPackageDialogMutation } from "../../api/_liberationApi";
import { landedOnSomething } from "../coordinatepicker/CoordinatePicker";
import { LatLng } from "leaflet";
import { useState, type CSSProperties } from "react";
import { useMapEvents } from "react-leaflet";

type MenuAnchor = {
  latlng: LatLng;
  containerPoint: { x: number; y: number };
};

const menuStyle: CSSProperties = {
  position: "absolute",
  zIndex: 1200,
  display: "flex",
  flexDirection: "column",
  gap: "4px",
  padding: "8px",
  background: "white",
  border: "1px solid #444",
  borderRadius: "4px",
  boxShadow: "2px 2px 6px rgba(0, 0, 0, 0.4)",
};

export default function SearchAreaCreationMenu() {
  const [anchor, setAnchor] = useState<MenuAnchor | null>(null);
  const [createPackage] = useOpenNewSearchAreaPackageDialogMutation();

  useMapEvents({
    contextmenu: (event) => {
      if (landedOnSomething(event.originalEvent.target)) {
        return;
      }
      setAnchor({ latlng: event.latlng, containerPoint: event.containerPoint });
    },
    click: () => setAnchor(null),
  });

  if (anchor === null) {
    return null;
  }

  const create = async (role: string) => {
    try {
      await createPackage({
        role,
        lat: anchor.latlng.lat,
        lng: anchor.latlng.lng,
      }).unwrap();
      setAnchor(null);
    } catch (error) {
      const detail =
        (error as { data?: { detail?: string } })?.data?.detail ??
        "Could not create the search box.";
      window.alert(detail);
    }
  };

  return (
    <div
      className="search-area-creation-menu"
      style={{ ...menuStyle, left: anchor.containerPoint.x, top: anchor.containerPoint.y }}
    >
      <button onClick={() => void create("Recon")}>
        New Recon box here (100 x 100 NM)
      </button>
      <button onClick={() => void create("KICAS")}>
        New KICAS box here (50 x 50 NM)
      </button>
      <button onClick={() => setAnchor(null)}>Cancel</button>
    </div>
  );
}
