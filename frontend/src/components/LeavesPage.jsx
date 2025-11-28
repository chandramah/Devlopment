import React, { useState, useEffect, useContext } from 'react';
import { AuthContext } from '../App';
import axios from 'axios';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Textarea } from './ui/textarea';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from './ui/dialog';
import Navigation from './Navigation';
import { toast } from 'sonner';
import { FileText, CheckCircle, XCircle } from 'lucide-react';
import { formatErrorMessage } from '../lib/errorHandler';

const LeavesPage = () => {
  const { user, token, API } = useContext(AuthContext);
  const [leaves, setLeaves] = useState([]);
  const [users, setUsers] = useState({});
  const [showRequestModal, setShowRequestModal] = useState(false);
  const [formData, setFormData] = useState({
    start_date: '',
    end_date: '',
    reason: ''
  });

  useEffect(() => {
    fetchLeaves();
    if (['admin', 'hr', 'manager'].includes(user?.role)) {
      fetchUsers();
    }
  }, []);

  const fetchLeaves = async () => {
    try {
      const response = await axios.get(`${API}/leaves`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setLeaves(response.data);
    } catch (error) {
      console.error('Failed to fetch leaves:', error);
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

  const handleRequestLeave = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/leaves`, formData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success('Leave request submitted!');
      setShowRequestModal(false);
      setFormData({ start_date: '', end_date: '', reason: '' });
      fetchLeaves();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to request leave');
    }
  };

  const handleUpdateLeaveStatus = async (leaveId, status) => {
    try {
      await axios.put(`${API}/leaves/${leaveId}`, { status }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success(`Leave ${status}!`);
      fetchLeaves();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update leave status');
    }
  };

  const canManageLeaves = ['admin', 'hr', 'manager'].includes(user?.role);

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-4xl font-bold" style={{ fontFamily: 'Space Grotesk, sans-serif' }} data-testid="leaves-page-title">Leave Management</h1>
          <Dialog open={showRequestModal} onOpenChange={setShowRequestModal}>
            <DialogTrigger asChild>
              <Button data-testid="request-leave-button">
                <FileText className="mr-2 h-4 w-4" />
                Request Leave
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-md">
              <DialogHeader>
                <DialogTitle>Request Leave</DialogTitle>
                <DialogDescription>Submit your leave request</DialogDescription>
              </DialogHeader>
              <form onSubmit={handleRequestLeave} className="space-y-4">
                <div>
                  <Label htmlFor="start_date">Start Date</Label>
                  <Input
                    id="start_date"
                    type="date"
                    value={formData.start_date}
                    onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
                    required
                    data-testid="leave-start-date-input"
                  />
                </div>
                <div>
                  <Label htmlFor="end_date">End Date</Label>
                  <Input
                    id="end_date"
                    type="date"
                    value={formData.end_date}
                    onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
                    required
                    data-testid="leave-end-date-input"
                  />
                </div>
                <div>
                  <Label htmlFor="reason">Reason</Label>
                  <Textarea
                    id="reason"
                    value={formData.reason}
                    onChange={(e) => setFormData({ ...formData, reason: e.target.value })}
                    required
                    rows={3}
                    data-testid="leave-reason-input"
                  />
                </div>
                <Button type="submit" className="w-full" data-testid="submit-leave-button">Submit Request</Button>
              </form>
            </DialogContent>
          </Dialog>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Leave Requests</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full" data-testid="leaves-table">
                <thead>
                  <tr className="border-b">
                    {canManageLeaves && <th className="text-left p-3">Employee</th>}
                    <th className="text-left p-3">Start Date</th>
                    <th className="text-left p-3">End Date</th>
                    <th className="text-left p-3">Reason</th>
                    <th className="text-left p-3">Status</th>
                    {canManageLeaves && <th className="text-left p-3">Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {leaves.map((leave) => (
                    <tr key={leave.id} className="border-b hover:bg-slate-50">
                      {canManageLeaves && <td className="p-3">{users[leave.user_id] || 'Unknown'}</td>}
                      <td className="p-3">{leave.start_date}</td>
                      <td className="p-3">{leave.end_date}</td>
                      <td className="p-3">{leave.reason}</td>
                      <td className="p-3">
                        <span className={`text-xs px-2 py-1 rounded capitalize ${
                          leave.status === 'approved' ? 'bg-green-100 text-green-800' :
                          leave.status === 'rejected' ? 'bg-red-100 text-red-800' :
                          'bg-yellow-100 text-yellow-800'
                        }`}>
                          {leave.status}
                        </span>
                      </td>
                      {canManageLeaves && (
                        <td className="p-3">
                          {leave.status === 'pending' && (
                            <div className="flex space-x-2">
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => handleUpdateLeaveStatus(leave.id, 'approved')}
                                className="text-green-600"
                                data-testid={`approve-leave-${leave.id}`}
                              >
                                <CheckCircle className="h-4 w-4" />
                              </Button>
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => handleUpdateLeaveStatus(leave.id, 'rejected')}
                                className="text-red-600"
                                data-testid={`reject-leave-${leave.id}`}
                              >
                                <XCircle className="h-4 w-4" />
                              </Button>
                            </div>
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
              {leaves.length === 0 && (
                <p className="text-center py-8 text-slate-500">No leave requests found</p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default LeavesPage;
