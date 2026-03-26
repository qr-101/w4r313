import React, { useEffect, useRef, useState } from 'react';
import { Box, CircularProgress, Typography } from '@mui/material';

let Cesium = null;

const CesiumMap = ({ events, militaryAssets, onEventClick }) => {
  const containerRef = useRef(null);
  const viewerRef = useRef(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const loadCesium = async () => {
      try {
        const CesiumModule = await import('cesium');
        Cesium = CesiumModule.default;
        
        Cesium.Ion.defaultAccessToken = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiJlYzU0YzM1Yi0xNzVhLTQ1YzgtODI2OS1hODQzNTJhYzEwNDMiLCJpZCI6MjQzNTM3LCJpYXQiOjE3MzI0NTQ4ODF9.YmJ0yCQHk3sSxrH_g4yN-PaxYVkH2PqkZ5pGKkUq_MQ';
        
        if (containerRef.current && !viewerRef.current) {
          viewerRef.current = new Cesium.Viewer(containerRef.current, {
            baseLayerPicker: false,
            animation: false,
            timeline: false,
            navigationHelpButton: true,
            homeButton: true,
            sceneModePicker: true,
            selectionIndicator: true,
            infoBox: false,
            skyBox: false,
            terrainProvider: new Cesium.EllipsoidTerrainProvider(),
            backgroundColor: Cesium.Color.fromCssColorString('#0a0a0a')
          });
          
          viewerRef.current.camera.setView({
            destination: Cesium.Cartesian3.fromDegrees(35.0, 35.0, 5000000),
            orientation: {
              heading: Cesium.Math.toRadians(0),
              pitch: Cesium.Math.toRadians(-30),
              roll: 0
            }
          });
          
          setLoading(false);
        }
      } catch (err) {
        console.error('Error loading Cesium:', err);
        setError(err.message);
        setLoading(false);
      }
    };
    
    loadCesium();
    
    return () => {
      if (viewerRef.current) {
        viewerRef.current.destroy();
        viewerRef.current = null;
      }
    };
  }, []);

  // تحديث الأحداث على الخريطة
  useEffect(() => {
    if (!viewerRef.current || !Cesium || loading) return;
    
    const viewer = viewerRef.current;
    const entities = viewer.entities;
    
    // حذف الكيانات القديمة
    const oldEntities = entities.values.filter(e => e.id && (e.id.startsWith('event-') || e.id.startsWith('asset-')));
    oldEntities.forEach(e => entities.remove(e));
    
    // إضافة الأحداث
    if (events && Array.isArray(events)) {
      events.forEach(event => {
        const lat = event.lat;
        const lng = event.lng;
        
        if (lat && lng && typeof lat === 'number' && typeof lng === 'number' && !isNaN(lat) && !isNaN(lng)) {
          const color = event.severity === 'critical' || event.severity === 'emergency' 
            ? Cesium.Color.RED 
            : Cesium.Color.ORANGE;
          
          try {
            entities.add({
              id: `event-${event.id}`,
              name: event.title || 'حدث',
              position: Cesium.Cartesian3.fromDegrees(lng, lat, 5000),
              point: {
                pixelSize: 15,
                color: color,
                outlineColor: Cesium.Color.WHITE,
                outlineWidth: 2
              },
              description: `
                <div style="padding: 10px;">
                  <h3>${event.title || 'حدث'}</h3>
                  <p>${event.description || 'لا يوجد وصف'}</p>
                  <p><strong>النوع:</strong> ${event.event_type || 'غير محدد'}</p>
                  <p><strong>الخطورة:</strong> ${event.severity || 'info'}</p>
                  <p><strong>الموقع:</strong> ${lat}, ${lng}</p>
                </div>
              `
            });
          } catch (err) {
            console.error('Error adding event:', err);
          }
        }
      });
    }
    
    // إضافة الأصول العسكرية
    if (militaryAssets && Array.isArray(militaryAssets)) {
      militaryAssets.forEach(asset => {
        const lat = asset.lat;
        const lng = asset.lng;
        
        if (lat && lng && typeof lat === 'number' && typeof lng === 'number' && !isNaN(lat) && !isNaN(lng)) {
          const color = asset.type === 'aircraft' ? Cesium.Color.CYAN : Cesium.Color.BLUE;
          
          try {
            entities.add({
              id: `asset-${asset.id}`,
              name: `${asset.type === 'aircraft' ? '✈️ ' : '🚢 '} ${asset.model || asset.identifier}`,
              position: Cesium.Cartesian3.fromDegrees(lng, lat, asset.type === 'aircraft' ? 10000 : 0),
              point: {
                pixelSize: asset.type === 'aircraft' ? 12 : 10,
                color: color,
                outlineColor: Cesium.Color.WHITE,
                outlineWidth: 1
              },
              description: `
                <div style="padding: 10px;">
                  <h3>${asset.type === 'aircraft' ? '✈️ ' : '🚢 '} ${asset.model || asset.identifier}</h3>
                  <p><strong>المعرف:</strong> ${asset.identifier}</p>
                  <p><strong>الدولة:</strong> ${asset.country || 'غير معروف'}</p>
                  <p><strong>الموقع:</strong> ${lat}, ${lng}</p>
                </div>
              `
            });
          } catch (err) {
            console.error('Error adding asset:', err);
          }
        }
      });
    }
    
  }, [events, militaryAssets, loading, Cesium]);

  if (error) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', bgcolor: '#0a0a0a' }}>
        <Box sx={{ textAlign: 'center', color: 'red' }}>
          <Typography variant="h6">خطأ في تحميل الخريطة</Typography>
          <Typography variant="body2">{error}</Typography>
        </Box>
      </Box>
    );
  }

  return (
    <Box sx={{ position: 'relative', width: '100%', height: '100vh' }}>
      <div ref={containerRef} style={{ width: '100%', height: '100%' }} />
      {loading && (
        <Box sx={{
          position: 'absolute',
          top: '50%',
          left: '50%',
          transform: 'translate(-50%, -50%)',
          bgcolor: 'rgba(0,0,0,0.8)',
          padding: '20px',
          borderRadius: '12px',
          textAlign: 'center'
        }}>
          <CircularProgress />
          <Typography sx={{ mt: 2, color: '#fff' }}>جاري تحميل الخريطة 3D...</Typography>
        </Box>
      )}
    </Box>
  );
};

export default CesiumMap;
