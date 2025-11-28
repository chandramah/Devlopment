import React, { useState, useEffect, useContext } from 'react';
import { AuthContext } from '../App';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import Navigation from './Navigation';
import { Calendar } from 'lucide-react';

const AttendancePage = () => {
  const { token, API } = useContext(AuthContext);
  const [attendanceRecords, setAttendanceRecords] = useState([]);
  const [users, setUsers] = useState({});

  useEffect(() => {
    fetchAttendance();
    fetchUsers();
  }, []);

  const fetchAttendance = async () => {
    try {
      const response = await axios.get(`${API}/attendance`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setAttendanceRecords(response.data);
    } catch (error) {
      console.error('Failed to fetch attendance:', error);
    }
  };

  const fetchUsers = async () => {
    try {
      const response = await axios.get(`${API}/users`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      const usersMap = {};
      response.data.forEach(user => {
        usersMap[user.id] = user.full_name;
      });
      setUsers(usersMap);
    } catch (error) {
      console.error('Failed to fetch users:', error);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="mb-8">
          <h1 className="text-4xl font-bold" style={{ fontFamily: 'Space Grotesk, sans-serif' }} data-testid="attendance-page-title">Attendance Records</h1>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center">
              <Calendar className="mr-2 h-5 w-5" />
              All Attendance
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full" data-testid="attendance-table">
                <thead>
                  <tr className="border-b">
                    <th className="text-left p-3">Employee</th>
                    <th className="text-left p-3">Date</th>
                    <th className="text-left p-3">Check In</th>
                    <th className="text-left p-3">Check Out</th>
                    <th className="text-left p-3">Work Hours</th>
                    <th className="text-left p-3">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {attendanceRecords.map((record) => (
                    <tr key={record.id} className="border-b hover:bg-slate-50">
                      <td className="p-3">{users[record.user_id] || 'Unknown'}</td>
                      <td className="p-3">{record.date}</td>
                      <td className="p-3">{new Date(record.check_in).toLocaleTimeString()}</td>
                      <td className="p-3">{record.check_out ? new Date(record.check_out).toLocaleTimeString() : '-'}</td>
                      <td className="p-3">{record.work_hours ? `${record.work_hours.toFixed(2)} hrs` : '-'}</td>
                      <td className="p-3">
                        <span className={`text-xs px-2 py-1 rounded capitalize ${
                          record.status === 'checked_out' ? 'bg-blue-100 text-blue-800' : 'bg-green-100 text-green-800'
                        }`}>
                          {record.status.replace('_', ' ')}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {attendanceRecords.length === 0 && (
                <p className="text-center py-8 text-slate-500">No attendance records found</p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default AttendancePage;
