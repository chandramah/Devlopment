import React, { useState, useEffect, useContext } from 'react';
import { AuthContext } from '../App';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import Navigation from './Navigation';
import { Clock, CheckCircle, XCircle, FileText } from 'lucide-react';
import { toast } from 'sonner';

const EmployeeDashboard = () => {
  const { user, token, API } = useContext(AuthContext);
  const navigate = useNavigate();
  const [attendanceStatus, setAttendanceStatus] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchAttendanceStatus();
  }, []);

  const fetchAttendanceStatus = async () => {
    try {
      const response = await axios.get(`${API}/attendance/my-status`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setAttendanceStatus(response.data);
    } catch (error) {
      console.error('Failed to fetch attendance status:', error);
    }
  };

  const handleCheckIn = async () => {
    setLoading(true);
    try {
      await axios.post(`${API}/attendance/check-in`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success('Checked in successfully!');
      fetchAttendanceStatus();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Check-in failed');
    } finally {
      setLoading(false);
    }
  };

  const handleCheckOut = async () => {
    setLoading(true);
    try {
      await axios.post(`${API}/attendance/check-out`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success('Checked out successfully!');
      fetchAttendanceStatus();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Check-out failed');
    } finally {
      setLoading(false);
    }
  };

  const isCheckedIn = attendanceStatus?.status === 'checked_in';
  const isCheckedOut = attendanceStatus?.status === 'checked_out';
  const notCheckedIn = attendanceStatus?.status === 'not_checked_in';

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      <div className="max-w-5xl mx-auto px-4 py-8">
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-2" style={{ fontFamily: 'Space Grotesk, sans-serif' }} data-testid="employee-dashboard-title">My Dashboard</h1>
          <p className="text-slate-600">Welcome back, {user?.full_name}</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          <Card className="col-span-2" data-testid="attendance-card">
            <CardHeader>
              <CardTitle className="flex items-center">
                <Clock className="mr-2 h-5 w-5" />
                Today's Attendance
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {notCheckedIn && (
                  <div className="text-center py-4">
                    <p className="text-slate-600 mb-4">You haven't checked in today</p>
                    <Button
                      onClick={handleCheckIn}
                      disabled={loading}
                      size="lg"
                      className="bg-green-600 hover:bg-green-700"
                      data-testid="check-in-button"
                    >
                      <CheckCircle className="mr-2 h-5 w-5" />
                      Check In
                    </Button>
                  </div>
                )}

                {isCheckedIn && (
                  <div className="text-center py-4">
                    <div className="flex items-center justify-center mb-4 text-green-600">
                      <CheckCircle className="h-8 w-8 mr-2" />
                      <span className="text-xl font-semibold">Checked In</span>
                    </div>
                    <p className="text-slate-600 mb-2">Check-in time: {new Date(attendanceStatus.attendance.check_in).toLocaleTimeString()}</p>
                    <Button
                      onClick={handleCheckOut}
                      disabled={loading}
                      size="lg"
                      className="bg-orange-600 hover:bg-orange-700"
                      data-testid="check-out-button"
                    >
                      <XCircle className="mr-2 h-5 w-5" />
                      Check Out
                    </Button>
                  </div>
                )}

                {isCheckedOut && (
                  <div className="text-center py-4">
                    <div className="flex items-center justify-center mb-4 text-blue-600">
                      <CheckCircle className="h-8 w-8 mr-2" />
                      <span className="text-xl font-semibold">Completed</span>
                    </div>
                    <div className="space-y-2 text-slate-600">
                      <p>Check-in: {new Date(attendanceStatus.attendance.check_in).toLocaleTimeString()}</p>
                      <p>Check-out: {new Date(attendanceStatus.attendance.check_out).toLocaleTimeString()}</p>
                      <p className="font-semibold text-lg">Work Hours: {attendanceStatus.attendance.work_hours?.toFixed(2)} hrs</p>
                    </div>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <Button onClick={() => navigate('/leaves')} className="w-full justify-start" variant="outline" data-testid="employee-nav-leaves">
              <FileText className="mr-2 h-4 w-4" />
              Request Leave
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default EmployeeDashboard;
