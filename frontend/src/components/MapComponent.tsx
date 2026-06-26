import { useEffect, useState } from "react";
import { MapContainer, TileLayer, Circle, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import L from "leaflet";

// Fix for default Leaflet icon paths in React
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png",
  iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png",
  shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png",
});

interface MapProps {
  state: any;
  isRiskDetected: boolean;
}

export default function MapComponent({ state, isRiskDetected }: MapProps) {
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) return null;

  // Center of our mock industrial facility
  const center: [number, number] = [20.0, 73.0];

  // Define some mock coordinates for the zones relative to the center
  const zones: Record<string, { lat: number; lng: number; radius: number; name: string }> = {
    "Zone A (Coke Oven)": { lat: 20.005, lng: 73.005, radius: 200, name: "Zone A" },
    "Zone B (Furnace)": { lat: 19.995, lng: 73.005, radius: 250, name: "Zone B" },
    "Zone C (Storage)": { lat: 20.005, lng: 72.995, radius: 150, name: "Zone C" },
    "Zone D (Processing)": { lat: 19.995, lng: 72.995, radius: 300, name: "Zone D" },
  };

  return (
    <div style={{ height: "100%", width: "100%", zIndex: 0 }}>
      <MapContainer
        center={center}
        zoom={14}
        style={{ height: "100%", width: "100%", zIndex: 1 }}
        zoomControl={false}
      >
        {/* Dark mode map tiles */}
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
        />

        {/* Render Zones */}
        {Object.keys(zones).map((zoneName) => {
          const zone = zones[zoneName];
          
          // Check if this zone has an active hot work permit
          const hasHotWork = state?.active_permits?.some(
            (p: any) => p.zone === zoneName && p.type === "Hot Work"
          );

          // Check if this zone has elevated gas
          const hasElevatedGas = state?.sensors?.some(
            (s: any) => s.zone === zoneName && s.type.startsWith("gas") && s.value > s.threshold * 0.5
          );

          // Determine circle color
          let color = "#3b82f6"; // Default Blue
          let fillColor = "#1d4ed8";
          
          if (hasHotWork && hasElevatedGas) {
            color = "#f43f5e"; // Rose / Critical
            fillColor = "#be123c";
          } else if (hasElevatedGas) {
            color = "#eab308"; // Yellow / Warning
            fillColor = "#ca8a04";
          } else if (hasHotWork) {
            color = "#a855f7"; // Purple / Permit active
            fillColor = "#7e22ce";
          }

          return (
            <Circle
              key={zoneName}
              center={[zone.lat, zone.lng]}
              radius={zone.radius}
              pathOptions={{
                color: color,
                fillColor: fillColor,
                fillOpacity: (hasHotWork && hasElevatedGas && isRiskDetected) ? 0.6 : 0.3,
                weight: 2,
                dashArray: hasHotWork ? "5, 5" : undefined,
              }}
            >
              <Popup className="bg-slate-900 border-none">
                <div className="p-1 text-slate-800">
                  <h3 className="font-bold text-sm mb-1">{zoneName}</h3>
                  {hasHotWork && <p className="text-xs text-purple-600 font-semibold mb-1">🔥 Hot Work Active</p>}
                  {hasElevatedGas && <p className="text-xs text-amber-600 font-semibold">⚠️ Elevated Gas</p>}
                </div>
              </Popup>
            </Circle>
          );
        })}
      </MapContainer>
    </div>
  );
}
