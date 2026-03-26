import React, { useState } from 'react';
import { 
  Box, Card, CardContent, TextField, Button, 
  Typography, Alert, InputAdornment, IconButton 
} from '@mui/material';
import { Visibility, VisibilityOff, Public } from '@mui/icons-material';
import axios from 'axios';
import toast from 'react-hot-toast';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8001';

const Login = ({ onLoginSuccess }) => {
  const [isLogin, setIsLogin] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    full_name: ''
  });

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      if (isLogin) {
        // تسجيل الدخول
        const response = await axios.post(`${API_URL}/api/auth/login`, {
          username: formData.username,
          password: formData.password
        });
        
        localStorage.setItem('token', response.data.access_token);
        axios.defaults.headers.common['Authorization'] = `Bearer ${response.data.access_token}`;
        
        toast.success('تم تسجيل الدخول بنجاح!');
        onLoginSuccess && onLoginSuccess();
      } else {
        // تسجيل مستخدم جديد
        const response = await axios.post(`${API_URL}/api/auth/register`, {
          email: formData.email,
          username: formData.username,
          password: formData.password,
          full_name: formData.full_name
        });
        
        toast.success('تم إنشاء الحساب بنجاح! يمكنك تسجيل الدخول الآن');
        setIsLogin(true);
        setFormData({ username: '', email: '', password: '', full_name: '' });
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'حدث خطأ، يرجى المحاولة مرة أخرى');
      toast.error(err.response?.data?.detail || 'حدث خطأ');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box sx={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: 'linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 100%)',
      p: 2
    }}>
      <Card sx={{ maxWidth: 450, width: '100%', bgcolor: 'rgba(26,26,46,0.95)', backdropFilter: 'blur(10px)' }}>
        <CardContent sx={{ p: 4 }}>
          <Box sx={{ textAlign: 'center', mb: 4 }}>
            <Public sx={{ fontSize: 60, color: '#2a6f8f' }} />
            <Typography variant="h4" sx={{ mt: 2, fontWeight: 'bold' }}>
              ConflictRadar
            </Typography>
            <Typography variant="body2" color="gray">
              منصة الرصد الجيوسياسي الفوري
            </Typography>
          </Box>

          {error && (
            <Alert severity="error" sx={{ mb: 3 }}>
              {error}
            </Alert>
          )}

          <form onSubmit={handleSubmit}>
            {!isLogin && (
              <TextField
                fullWidth
                label="البريد الإلكتروني"
                name="email"
                type="email"
                value={formData.email}
                onChange={handleChange}
                margin="normal"
                required
                sx={{ input: { color: '#fff' }, label: { color: '#888' } }}
              />
            )}
            
            {!isLogin && (
              <TextField
                fullWidth
                label="الاسم الكامل"
                name="full_name"
                value={formData.full_name}
                onChange={handleChange}
                margin="normal"
                sx={{ input: { color: '#fff' }, label: { color: '#888' } }}
              />
            )}
            
            <TextField
              fullWidth
              label="اسم المستخدم أو البريد"
              name="username"
              value={formData.username}
              onChange={handleChange}
              margin="normal"
              required
              sx={{ input: { color: '#fff' }, label: { color: '#888' } }}
            />
            
            <TextField
              fullWidth
              label="كلمة المرور"
              name="password"
              type={showPassword ? 'text' : 'password'}
              value={formData.password}
              onChange={handleChange}
              margin="normal"
              required
              sx={{ input: { color: '#fff' }, label: { color: '#888' } }}
              InputProps={{
                endAdornment: (
                  <InputAdornment position="end">
                    <IconButton onClick={() => setShowPassword(!showPassword)} edge="end">
                      {showPassword ? <VisibilityOff /> : <Visibility />}
                    </IconButton>
                  </InputAdornment>
                ),
              }}
            />
            
            <Button
              type="submit"
              fullWidth
              variant="contained"
              disabled={loading}
              sx={{
                mt: 3,
                mb: 2,
                bgcolor: '#2a6f8f',
                '&:hover': { bgcolor: '#1e5570' },
                py: 1.5
              }}
            >
              {loading ? 'جاري...' : (isLogin ? 'تسجيل الدخول' : 'إنشاء حساب')}
            </Button>
            
            <Button
              fullWidth
              onClick={() => {
                setIsLogin(!isLogin);
                setError('');
                setFormData({ username: '', email: '', password: '', full_name: '' });
              }}
              sx={{ color: '#2a6f8f' }}
            >
              {isLogin ? 'ليس لديك حساب؟ إنشاء حساب جديد' : 'لديك حساب بالفعل؟ تسجيل الدخول'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </Box>
  );
};

export default Login;
