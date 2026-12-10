import { selectMapCenter } from "../../api/mapSlice";
import { useAppSelector } from "../../app/hooks";
import CoordinatePicker from "../coordinatepicker";
import SavedPointsLayer from "../coordinatepicker/SavedPointsLayer";
import MapLayersControl from "../maplayers/MapLayersControl";
import LeafletRuler from "../ruler/Ruler";
import SearchAreaCreationMenu from "../searchareas/SearchAreaCreationMenu";
import "./LiberationMap.css";
import { Map } from "leaflet";
import { useEffect, useRef } from "react";
import { MapContainer, ScaleControl } from "react-leaflet";

export default function LiberationMap() {
  const map = useRef<Map>(null);
  const mapCenter = useAppSelector(selectMapCenter);
  useEffect(() => {
    map.current?.setView(mapCenter, map.current?.getZoom() ?? 8, { animate: true, duration: 1 });
  });
  return (
    <MapContainer zoom={map.current?.getZoom() ?? 8} zoomControl={false} ref={map}>
      <ScaleControl />
      <LeafletRuler />
      <MapLayersControl />
      <SavedPointsLayer />
      <CoordinatePicker />
      <SearchAreaCreationMenu />
    </MapContainer>
  );
}
