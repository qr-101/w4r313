import React, { useState } from 'react';
import { Box, Card, CardContent, Typography, Chip, IconButton } from '@mui/material';
import { Close, LocationOn, Warning, Info, Error } from '@mui/icons-material';

const ConflictMap = ({ events, onEventClick }) => {
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [hoveredEvent, setHoveredEvent] = useState(null);

  // تحديد اللون حسب الخطورة
  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'critical':
      case 'emergency':
        return '#f44336';
      case 'warning':
        return '#ff9800';
      default:
        return '#2196f3';
    }
  };

  const getSeverityIcon = (severity) => {
    switch (severity) {
      case 'critical':
      case 'emergency':
        return <Error sx={{ fontSize: 20 }} />;
      case 'warning':
        return <Warning sx={{ fontSize: 20 }} />;
      default:
        return <Info sx={{ fontSize: 20 }} />;
    }
  };

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', bgcolor: '#0a0a0a' }}>
      {/* خريطة بسيطة (خلفية) */}
      <Box sx={{
        flex: 1,
        background: 'linear-gradient(135deg, #0a2a3a 0%, #0a1a2a 100%)',
        position: 'relative',
        overflow: 'auto',
        minHeight: '400px'
      }}>
        {/* نقاط الأحداث */}
        {events && events.map((event) => (
          event.lat && event.lng && (
            <div
              key={event.id}
              style={{
                position: 'absolute',
                left: `${((event.lng + 180) / 360) * 100}%`,
                top: `${((90 - event.lat) / 180) * 100}%`,
                transform: 'translate(-50%, -50%)',
                cursor: 'pointer',
                zIndex: hoveredEvent?.id === event.id ? 100 : 10
              }}
              onClick={() => {
                setSelectedEvent(event);
                onEventClick && onEventClick(event);
              }}
              onMouseEnter={() => setHoveredEvent(event)}
              onMouseLeave={() => setHoveredEvent(null)}
            >
              <Box sx={{
                width: hoveredEvent?.id === event.id ? 48 : 32,
                height: hoveredEvent?.id === event.id ? 48 : 32,
                borderRadius: '50%',
                bgcolor: getSeverityColor(event.severity),
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                boxShadow: `0 0 ${hoveredEvent?.id === event.id ? 20 : 10}px ${getSeverityColor(event.severity)}`,
                transition: 'all 0.2s ease',
                animation: 'pulse 2s infinite'
              }}>
                {getSeverityIcon(event.severity)}
              </Box>
              {hoveredEvent?.id === event.id && (
                <Box sx={{
                  position: 'absolute',
                  top: -40,
                  left: '50%',
                  transform: 'translateX(-50%)',
                  bgcolor: 'rgba(0,0,0,0.9)',
                  color: '#fff',
                  px: 1.5,
                  py: 0.5,
                  borderRadius: 1,
                  fontSize: '12px',
                  whiteSpace: 'nowrap',
                  border: `1px solid ${getSeverityColor(event.severity)}`
                }}>
                  {event.title.length > 30 ? event.title.substring(0, 30) + '...' : event.title}
                </Box>
              )}
            </div>
          )
        ))}
        
        {/* خريطة بسيطة كخلفية */}
        <Box sx={{
          position: 'absolute',
          bottom: 10,
          right: 10,
          background: 'rgba(0,0,0,0.7)',
          padding: '5px 10px',
          borderRadius: 1,
          fontSize: '10px',
          color: '#888'
        }}>
          🗺️ خريطة العالم | الأحداث: {events?.length || 0}
        </Box>
      </Box>

      {/* لوحة تفاصيل الحدث المختار */}
      {selectedEvent && (
        <Card sx={{
          position: 'absolute',
          bottom: 80,
          right: 20,
          left: 20,
          maxWidth: 400,
          bgcolor: 'rgba(0,0,0,0.95)',
          backdropFilter: 'blur(10px)',
          borderLeft: `4px solid ${getSeverityColor(selectedEvent.severity)}`,
          zIndex: 1000
        }}>
          <CardContent>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
              <Typography variant="h6" sx={{ color: getSeverityColor(selectedEvent.severity) }}>
                {selectedEvent.title}
              </Typography>
              <IconButton size="small" onClick={() => setSelectedEvent(null)} sx={{ color: '#fff' }}>
                <Close sx={{ fontSize: 16 }} />
              </IconButton>
            </Box>
            <Typography variant="body2" sx={{ mt: 1, color: '#ccc' }}>
              {selectedEvent.description}
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, mt: 2, flexWrap: 'wrap' }}>
              <Chip 
                icon={<LocationOn sx={{ fontSize: 14 }} />} 
                label={selectedEvent.location_name || 'موقع غير معروف'} 
                size="small" 
                sx={{ bgcolor: '#1a1a1a', color: '#fff' }}
              />
              <Chip 
                label={`📅 ${new Date(selectedEvent.occurred_at).toLocaleString('ar')}`} 
                size="small" 
                sx={{ bgcolor: '#1a1a1a', color: '#fff' }}
              />
              <Chip 
                label={`⚠️ ${selectedEvent.severity}`} 
                size="small" 
                sx={{ bgcolor: getSeverityColor(selectedEvent.severity) + '20', color: getSeverityColor(selectedEvent.severity) }}
              />
            </Box>
          </CardContent>
        </Card>
      )}

      <style>{`
        @keyframes pulse {
          0% { opacity: 1; transform: scale(1); }
          50% { opacity: 0.8; transform: scale(1.1); }
          100% { opacity: 1; transform: scale(1); }
        }
      `}</style>
    </Box>
  );
};

export default ConflictMap;
