import React, { useContext } from 'react';
import { AuthContext } from '../App';
import { useNavigate } from 'react-router-dom';
import { Button } from './ui/button';
import { LogOut, Home, Users, Calendar, FileText, Building2 } from 'lucide-react';

const Navigation = () => {
  const { user, logout } = useContext(AuthContext);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <nav className="bg-white shadow-sm border-b">
      <div className="max-w-7xl mx-auto px-4">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-8">
            <h2 className="text-xl font-bold" style={{ fontFamily: 'Space Grotesk, sans-serif', color: '#667eea' }}>EmployeeHub</h2>
            <div className="hidden md:flex space-x-4">
              <Button variant="ghost" onClick={() => navigate('/')} data-testid="nav-home">
                <Home className="mr-2 h-4 w-4" />
                Home
              </Button>
              {['admin', 'hr'].includes(user?.role) && (
                <>
                  <Button variant="ghost" onClick={() => navigate('/employees')} data-testid="nav-employees">
                    <Users className="mr-2 h-4 w-4" />
                    Employees
                  </Button>
                  <Button variant="ghost" onClick={() => navigate('/departments')} data-testid="nav-departments">
                    <Building2 className="mr-2 h-4 w-4" />
                    Departments
                  </Button>
                </>
              )}
              {['admin', 'hr', 'manager'].includes(user?.role) && (
                <Button variant="ghost" onClick={() => navigate('/attendance')} data-testid="nav-attendance">
                  <Calendar className="mr-2 h-4 w-4" />
                  Attendance
                </Button>
              )}
              <Button variant="ghost" onClick={() => navigate('/leaves')} data-testid="nav-leaves">
                <FileText className="mr-2 h-4 w-4" />
                Leaves
              </Button>
            </div>
          </div>
          <div className="flex items-center space-x-4">
            <div className="text-right hidden sm:block">
              <p className="text-sm font-medium">{user?.full_name}</p>
              <p className="text-xs text-slate-500 capitalize">{user?.role}</p>
            </div>
            <Button variant="outline" onClick={handleLogout} data-testid="logout-button">
              <LogOut className="mr-2 h-4 w-4" />
              Logout
            </Button>
          </div>
        </div>
      </div>
    </nav>
  );
};

export default Navigation;
