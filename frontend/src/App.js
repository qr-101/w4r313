import React, { useState, useEffect } from 'react';
import { Toaster, toast } from 'react-hot-toast';
import axios from 'axios';
import CesiumMap from './components/Map3D/CesiumMap';
import Dashboard from './components/Dashboard/Dashboard';
import NewsTicker from './components/Dashboard/NewsTicker';
import Login from './components/Auth/Login';
import { Box, AppBar, Toolbar, Typography, Button, Avatar, Menu, MenuItem, CircularProgress } from '@mui/material';
import { Public } from '@mui/icons-material';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8001';

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [events, setEvents] = useState([]);
  const [militaryAssets, setMilitaryAssets] = useState([]);
  const [stats, setStats] = useState(null);
  const [user, setUser] = useState(null);
  const [anchorEl, setAnchorEl] = useState(null);
  const [showDashboard, setShowDashboard] = useState(true);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchUser();
      fetchEvents();
      fetchMilitaryAssets();
    } else {
      setLoading(false);
    }
  }, []);

  const fetchUser = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/auth/me`);
      setUser(response.data);
      setIsAuthenticated(true);
    } catch (error) {
      localStorage.removeItem('token');
      setIsAuthenticated(false);
    } finally {
      setLoading(false);
    }
  };

  const fetchEvents = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/events?limit=50`);
      setEvents(response.data);
    } catch (error) {
      console.error('Error fetching events:', error);
    }
  };

  const fetchMilitaryAssets = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/assets/military`);
      setMilitaryAssets(response.data);
    } catch (error) {
      console.error('Error fetching military assets:', error);
    }
  };

  const handleLoginSuccess = () => {
    fetchUser();
    fetchEvents();
    fetchMilitaryAssets();
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
    setIsAuthenticated(false);
    setUser(null);
    toast.success('تم تسجيل الخروج');
    handleMenuClose();
  };

  const handleMenuOpen = (event) => {
    setAnchorEl(event.currentTarget);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
  };

  const handleEventSelect = (event) => {
    toast.success(`تم تحديد: ${event.title || event.model}`);
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', bgcolor: '#0a0a0a' }}>
        <CircularProgress />
        <Typography sx={{ ml: 2, color: '#fff' }}>جاري تحميل المنصة...</Typography>
      </Box>
    );
  }

  if (!isAuthenticated) {
    return (
      <>
        <Toaster position="top-right" />
        <Login onLoginSuccess={handleLoginSuccess} />
      </>
    );
  }

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100vh', overflow: 'hidden' }}>
      <Toaster position="top-right" />
      
      <AppBar position="static" sx={{ bgcolor: '#0a0a0a', borderBottom: '1px solid #333' }}>
        <Toolbar>
          <Public sx={{ mr: 1, color: '#2a6f8f' }} />
          <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 'bold' }}>
            ConflictRadar | الرصد الجيوسياسي الفوري 3D
          </Typography>
          
          <Button 
            color="inherit" 
            onClick={() => setShowDashboard(!showDashboard)}
            sx={{ mx: 1 }}
          >
            {showDashboard ? '🗺️ إخفاء اللوحة' : '📊 عرض اللوحة'}
          </Button>
          
          <Box sx={{ ml: 2 }}>
            <Avatar 
              sx={{ bgcolor: '#2a6f8f', cursor: 'pointer' }}
              onClick={handleMenuOpen}
            >
              {user?.username?.charAt(0).toUpperCase() || 'U'}
            </Avatar>
            <Menu
              anchorEl={anchorEl}
              open={Boolean(anchorEl)}
              onClose={handleMenuClose}
            >
              <MenuItem disabled>
                <Typography variant="body2">{user?.full_name || user?.username}</Typography>
              </MenuItem>
              <MenuItem disabled>
                <Typography variant="caption" color="gray">الدور: {user?.role}</Typography>
              </MenuItem>
              <MenuItem onClick={handleLogout}>تسجيل الخروج</MenuItem>
            </Menu>
          </Box>
        </Toolbar>
      </AppBar>
      
      <Box sx={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        <Box sx={{ flex: showDashboard ? 2 : 1, overflow: 'auto' }}>
          <CesiumMap 
            events={events} 
            militaryAssets={militaryAssets}
            onEventClick={handleEventSelect}
          />
        </Box>
        {showDashboard && (
          <Box sx={{ width: 380, overflow: 'auto', bgcolor: '#0a0a0a', borderLeft: '1px solid #333' }}>
            <Dashboard onStatsUpdate={setStats} />
          </Box>
        )}
      </Box>
      
      <NewsTicker onEventSelect={handleEventSelect} />
    </Box>
  );
}

export default App;
