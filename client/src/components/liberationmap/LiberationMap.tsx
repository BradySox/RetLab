import { selectMapCenter } from "../../api/mapSlice";
import { useAppSelector } from "../../app/hooks";
import CoordinatePicker from "../coordinatepicker";
import SavedPointsLayer from "../coordinatepicker/SavedPointsLayer";
import GroundDestinationMode from "../grounddestination/GroundDestinationMap";
import MapLayersControl from "../maplayers/MapLayersControl";
import LeafletRuler from "../ruler/Ruler";
import SearchAreaCreationMenu from "../searchareas/SearchAreaCreationMenu";
import "./LiberationMap.css";
import { Map } from "leaflet";
import { useCallback, useEffect, useRef, useState } from "react";
import { MapContainer, ScaleControl } from "react-leaflet";

export default function LiberationMap() {
  const map = useRef<Map>(null);
  const mapCenter = useAppSelector(selectMapCenter);
  // While a ground destination is picked, the map belongs to that pick: the
  // other click tools are unmounted and the view stays where the pick put it.
  const [selecting, setSelecting] = useState(false);
  const selectingRef = useRef(false);
  const selectionChanged = useCallback((active: boolean) => {
    selectingRef.current = active;
    setSelecting(active);
  }, []);
  useEffect(() => {
    if (selectingRef.current) return;
    map.current?.setView(mapCenter, map.current?.getZoom() ?? 8, {
      animate: true,
      duration: 1,
    });
  });
  return (
    <MapContainer
      zoom={map.current?.getZoom() ?? 8}
      zoomControl={false}
      ref={map}
    >
      <ScaleControl />
      {!selecting && <LeafletRuler />}
      <MapLayersControl />
      {!selecting && <SavedPointsLayer />}
      {!selecting && <CoordinatePicker />}
      {!selecting && <SearchAreaCreationMenu />}
      <GroundDestinationMode onActiveChange={selectionChanged} />
    </MapContainer>
  );
}
