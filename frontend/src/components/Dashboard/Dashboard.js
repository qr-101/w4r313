import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { 
  Card, CardContent, Typography, Grid, Box, 
  LinearProgress, Chip, Avatar 
} from '@mui/material';
import {
  TrendingUp, TrendingDown, Event, People, 
  Warning, CheckCircle, Public
} from '@mui/icons-material';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8001';

const Dashboard = ({ onStatsUpdate }) => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [tensionData, setTensionData] = useState([]);

  useEffect(() => {
    fetchStats();
    const interval = setInterval(fetchStats, 30000); // تحديث كل 30 ثانية
    return () => clearInterval(interval);
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/stats`);
      setStats(response.data);
      onStatsUpdate && onStatsUpdate(response.data);
      
      // تحديث بيانات التوتر (محاكاة)
      setTensionData([
        { day: 'الأحد', value: 45 },
        { day: 'الإثنين', value: 52 },
        { day: 'الثلاثاء', value: 48 },
        { day: 'الأربعاء', value: 61 },
        { day: 'الخميس', value: 58 },
        { day: 'الجمعة', value: 67 },
        { day: 'السبت', value: response.data.critical_events * 15 || 55 },
      ]);
    } catch (error) {
      console.error('Error fetching stats:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <Box sx={{ p: 3 }}>
        <LinearProgress />
        <Typography sx={{ mt: 2, textAlign: 'center' }}>جاري تحميل البيانات...</Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ p: 3, bgcolor: '#0a0a0a', minHeight: '100vh' }}>
      <Typography variant="h4" sx={{ mb: 3, color: '#fff', fontWeight: 'bold' }}>
        📊 لوحة التحكم
      </Typography>
      
      <Grid container spacing={3}>
        {/* بطاقة إجمالي الأحداث */}
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ bgcolor: '#1a1a1a', color: '#fff' }}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Box>
                  <Typography color="gray" gutterBottom>إجمالي الأحداث</Typography>
                  <Typography variant="h4">{stats?.total_events || 0}</Typography>
                </Box>
                <Avatar sx={{ bgcolor: '#2a6f8f' }}>
                  <Event />
                </Avatar>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        {/* بطاقة الأحداث المؤكدة */}
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ bgcolor: '#1a1a1a', color: '#fff' }}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Box>
                  <Typography color="gray" gutterBottom>أحداث مؤكدة</Typography>
                  <Typography variant="h4">{stats?.confirmed_events || 0}</Typography>
                </Box>
                <Avatar sx={{ bgcolor: '#2e7d32' }}>
                  <CheckCircle />
                </Avatar>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        {/* بطاقة الأحداث الحرجة */}
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ bgcolor: '#1a1a1a', color: '#fff' }}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Box>
                  <Typography color="gray" gutterBottom>أحداث حرجة</Typography>
                  <Typography variant="h4" color="error">{stats?.critical_events || 0}</Typography>
                </Box>
                <Avatar sx={{ bgcolor: '#d32f2f' }}>
                  <Warning />
                </Avatar>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        {/* بطاقة المستخدمين النشطين */}
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ bgcolor: '#1a1a1a', color: '#fff' }}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Box>
                  <Typography color="gray" gutterBottom>مستخدمين نشطين</Typography>
                  <Typography variant="h4">{stats?.active_users || 0}</Typography>
                </Box>
                <Avatar sx={{ bgcolor: '#f57c00' }}>
                  <People />
                </Avatar>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        {/* مؤشر التوتر العالمي */}
        <Grid item xs={12} md={6}>
          <Card sx={{ bgcolor: '#1a1a1a', color: '#fff' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>🌍 مؤشر التوتر العالمي</Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Typography variant="h3" sx={{ mr: 2 }}>{stats?.critical_events * 12 || 0}</Typography>
                <Chip 
                  icon={<TrendingUp />} 
                  label="+12% عن الأسبوع الماضي" 
                  color="error" 
                  size="small" 
                />
              </Box>
              <ResponsiveContainer width="100%" height={200}>
                <LineChart data={tensionData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                  <XAxis dataKey="day" stroke="#888" />
                  <YAxis stroke="#888" />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#1a1a1a', border: 'none' }}
                    labelStyle={{ color: '#fff' }}
                  />
                  <Line type="monotone" dataKey="value" stroke="#ff6b6b" strokeWidth={2} dot={{ fill: '#ff6b6b' }} />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>
        
        {/* توزيع الأحداث حسب النوع */}
        <Grid item xs={12} md={6}>
          <Card sx={{ bgcolor: '#1a1a1a', color: '#fff' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>📈 توزيع الأحداث</Typography>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={[
                  { name: 'عسكرية', value: 2 },
                  { name: 'سياسية', value: 1 },
                  { name: 'حدودية', value: 1 },
                  { name: 'جوية', value: 1 },
                ]}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                  <XAxis dataKey="name" stroke="#888" />
                  <YAxis stroke="#888" />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#1a1a1a', border: 'none' }}
                    labelStyle={{ color: '#fff' }}
                  />
                  <Bar dataKey="value" fill="#2a6f8f" />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Dashboard;
