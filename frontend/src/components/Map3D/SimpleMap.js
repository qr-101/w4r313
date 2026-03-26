import React from 'react';
import { MapContainer, TileLayer, Marker, Popup, CircleMarker } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// إصلاح أيقونات Leaflet
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

const SimpleMap = ({ events, militaryAssets, onEventClick }) => {
  const getMarkerColor = (severity, type) => {
    if (type === 'aircraft') return 'blue';
    if (type === 'naval_vessel') return 'purple';
    if (severity === 'critical' || severity === 'emergency') return 'red';
    if (severity === 'warning') return 'orange';
    return 'green';
  };

  return (
    <MapContainer
      center={[35.0, 35.0]}
      zoom={5}
      style={{ height: '100%', width: '100%', background: '#0a0a0a' }}
      zoomControl={true}
    >
      <TileLayer
        url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; CartoDB'
      />
      
      {/* عرض الأحداث */}
      {events && events.map((event) => (
        event.lat && event.lng && (
          <CircleMarker
            key={`event-${event.id}`}
            center={[event.lat, event.lng]}
            radius={12}
            fillColor={getMarkerColor(event.severity)}
            color="white"
            weight={2}
            opacity={1}
            fillOpacity={0.8}
            eventHandlers={{
              click: () => onEventClick && onEventClick(event)
            }}
          >
            <Popup>
              <div>
                <strong>{event.title}</strong>
                <p>{event.description}</p>
                <small>{event.location_name || `${event.lat}, ${event.lng}`}</small>
              </div>
            </Popup>
          </CircleMarker>
        )
      ))}
      
      {/* عرض الأصول العسكرية */}
      {militaryAssets && militaryAssets.map((asset) => (
        asset.lat && asset.lng && (
          <Marker
            key={`asset-${asset.id}`}
            position={[asset.lat, asset.lng]}
            icon={L.divIcon({
              html: asset.type === 'aircraft' ? '✈️' : '🚢',
              className: 'custom-marker',
              iconSize: [25, 25]
            })}
            eventHandlers={{
              click: () => onEventClick && onEventClick(asset)
            }}
          >
            <Popup>
              <div>
                <strong>{asset.type === 'aircraft' ? '✈️ ' : '🚢 '}{asset.model || asset.identifier}</strong>
                <p>الدولة: {asset.country || 'غير معروف'}</p>
                <small>{asset.lat}, {asset.lng}</small>
              </div>
            </Popup>
          </Marker>
        )
      ))}
    </MapContainer>
  );
};

export default SimpleMap;
