import React, { useState, useEffect, useContext } from 'react';
import { AuthContext } from '../App';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import Navigation from './Navigation';
import { Users, Building2, Calendar, FileText } from 'lucide-react';

const AdminDashboard = () => {
  const { user, token, API } = useContext(AuthContext);
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API}/dashboard/stats`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setStats(response.data);
    } catch (error) {
      console.error('Failed to fetch stats:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      <Navigation />
      <div className="max-w-7xl mx-auto px-4 py-8 page-transition">
        <div className="mb-8 animate-fade-in">
          <h1 className="text-4xl font-bold mb-2" style={{ fontFamily: 'Space Grotesk, sans-serif' }} data-testid="admin-dashboard-title">Admin Dashboard</h1>
          <p className="text-slate-600">Welcome back, {user?.full_name}</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8 stagger-animation">
          <Card className="stat-card card-hover" data-testid="stat-card-employees">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Total Employees</CardTitle>
              <Users className="h-5 w-5 text-blue-600 icon-bounce" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{stats?.total_employees || 0}</div>
            </CardContent>
          </Card>

          <Card className="stat-card card-hover" data-testid="stat-card-departments">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Departments</CardTitle>
              <Building2 className="h-5 w-5 text-green-600 icon-bounce" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{stats?.total_departments || 0}</div>
            </CardContent>
          </Card>

          <Card className="stat-card card-hover" data-testid="stat-card-attendance">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Today's Attendance</CardTitle>
              <Calendar className="h-5 w-5 text-purple-600 icon-bounce" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{stats?.today_attendance || 0}</div>
            </CardContent>
          </Card>

          <Card className="stat-card card-hover" data-testid="stat-card-leaves">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Pending Leaves</CardTitle>
              <FileText className="h-5 w-5 text-orange-600 icon-bounce" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{stats?.pending_leaves || 0}</div>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 animate-fade-in-up">
          <Card className="card-hover">
            <CardHeader>
              <CardTitle>Quick Actions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Button onClick={() => navigate('/employees')} className="w-full justify-start glow" variant="outline" data-testid="nav-employees-btn">
                <Users className="mr-2 h-4 w-4" />
                Manage Employees
              </Button>
              <Button onClick={() => navigate('/departments')} className="w-full justify-start glow" variant="outline" data-testid="nav-departments-btn">
                <Building2 className="mr-2 h-4 w-4" />
                Manage Departments
              </Button>
              <Button onClick={() => navigate('/attendance')} className="w-full justify-start glow" variant="outline" data-testid="nav-attendance-btn">
                <Calendar className="mr-2 h-4 w-4" />
                View Attendance
              </Button>
              <Button onClick={() => navigate('/leaves')} className="w-full justify-start glow" variant="outline" data-testid="nav-leaves-btn">
                <FileText className="mr-2 h-4 w-4" />
                Manage Leaves
              </Button>
            </CardContent>
          </Card>

          <Card className="card-hover">
            <CardHeader>
              <CardTitle>System Overview</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex justify-between items-center animate-slide-in-right">
                  <span className="text-slate-600">Active Users</span>
                  <span className="font-semibold">{stats?.total_employees || 0}</span>
                </div>
                <div className="flex justify-between items-center animate-slide-in-right">
                  <span className="text-slate-600">Attendance Rate</span>
                  <span className="font-semibold">
                    {stats?.total_employees > 0
                      ? Math.round((stats.today_attendance / stats.total_employees) * 100)
                      : 0}%
                  </span>
                </div>
                <div className="flex justify-between items-center animate-slide-in-right">
                  <span className="text-slate-600">Pending Actions</span>
                  <span className="font-semibold">{stats?.pending_leaves || 0}</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default AdminDashboard;
