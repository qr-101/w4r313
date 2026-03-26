import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { Box, Typography, Chip, IconButton } from '@mui/material';
import { Close, Warning, Info, Error } from '@mui/icons-material';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8001';

const NewsTicker = ({ onEventSelect }) => {
  const [events, setEvents] = useState([]);
  const [selectedEvent, setSelectedEvent] = useState(null);

  useEffect(() => {
    fetchEvents();
    const interval = setInterval(fetchEvents, 10000); // تحديث كل 10 ثواني
    return () => clearInterval(interval);
  }, []);

  const fetchEvents = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/events?limit=10`);
      setEvents(response.data);
    } catch (error) {
      console.error('Error fetching events:', error);
    }
  };

  const getSeverityIcon = (severity) => {
    switch (severity) {
      case 'critical':
      case 'emergency':
        return <Error sx={{ fontSize: 16, color: '#f44336' }} />;
      case 'warning':
        return <Warning sx={{ fontSize: 16, color: '#ff9800' }} />;
      default:
        return <Info sx={{ fontSize: 16, color: '#2196f3' }} />;
    }
  };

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

  return (
    <Box sx={{
      position: 'fixed',
      bottom: 0,
      left: 0,
      right: 0,
      background: 'rgba(0,0,0,0.95)',
      backdropFilter: 'blur(10px)',
      borderTop: '1px solid #333',
      zIndex: 1000,
      maxHeight: selectedEvent ? '300px' : '60px',
      transition: 'max-height 0.3s ease',
      overflow: 'hidden'
    }}>
      {/* شريط الأخبار */}
      <Box sx={{
        display: 'flex',
        alignItems: 'center',
        height: '60px',
        overflow: 'hidden',
        position: 'relative',
        px: 2
      }}>
        <Chip 
          label="LIVE" 
          size="small" 
          sx={{ 
            bgcolor: '#f44336', 
            color: '#fff',
            mr: 2,
            animation: 'pulse 1.5s infinite',
            '@keyframes pulse': {
              '0%': { opacity: 1 },
              '50%': { opacity: 0.5 },
              '100%': { opacity: 1 }
            }
          }} 
        />
        
        <Box sx={{ flex: 1, overflow: 'hidden' }}>
          <Box sx={{ display: 'flex', animation: 'scroll 30s linear infinite' }}>
            {events.map((event, index) => (
              <Box
                key={event.id}
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  mr: 4,
                  cursor: 'pointer',
                  '&:hover': { opacity: 0.8 }
                }}
                onClick={() => {
                  setSelectedEvent(event);
                  onEventSelect && onEventSelect(event);
                }}
              >
                {getSeverityIcon(event.severity)}
                <Typography sx={{ ml: 1, fontSize: '14px', whiteSpace: 'nowrap' }}>
                  {event.title}
                </Typography>
                <Typography sx={{ ml: 2, fontSize: '12px', color: '#888' }}>
                  {new Date(event.occurred_at).toLocaleTimeString('ar')}
                </Typography>
              </Box>
            ))}
          </Box>
        </Box>
      </Box>

      {/* تفاصيل الحدث المختار */}
      {selectedEvent && (
        <Box sx={{ p: 2, borderTop: '1px solid #333', bgcolor: '#0a0a0a' }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
            <Box sx={{ flex: 1 }}>
              <Typography variant="h6" sx={{ color: getSeverityColor(selectedEvent.severity) }}>
                {selectedEvent.title}
              </Typography>
              <Typography variant="body2" sx={{ mt: 1, color: '#ccc' }}>
                {selectedEvent.description}
              </Typography>
              <Box sx={{ display: 'flex', gap: 2, mt: 2 }}>
                <Chip label={`📍 ${selectedEvent.location_name || 'غير معروف'}`} size="small" />
                <Chip label={`📅 ${new Date(selectedEvent.occurred_at).toLocaleString('ar')}`} size="small" />
                <Chip label={`⚠️ ${selectedEvent.severity}`} size="small" sx={{ bgcolor: getSeverityColor(selectedEvent.severity) + '20', color: getSeverityColor(selectedEvent.severity) }} />
              </Box>
            </Box>
            <IconButton onClick={() => setSelectedEvent(null)} sx={{ color: '#fff' }}>
              <Close />
            </IconButton>
          </Box>
        </Box>
      )}

      <style>{`
        @keyframes scroll {
          0% { transform: translateX(0); }
          100% { transform: translateX(-50%); }
        }
      `}</style>
    </Box>
  );
};

export default NewsTicker;
