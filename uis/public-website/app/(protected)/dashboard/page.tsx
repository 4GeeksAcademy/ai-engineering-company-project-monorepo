'use client';

import { useAuth } from '@/context/AuthContext';
import { useRouter } from 'next/navigation';

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const router = useRouter();

  const handleLogout = () => {
    logout();
  };

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Welcome, {user?.name}!</h1>
        <button onClick={handleLogout} className="btn-logout">
          Logout
        </button>
      </header>

      <section className="dashboard-content">
        <div className="card">
          <h2>Patient Profile</h2>
          <dl>
            <dt>Name:</dt>
            <dd>{user?.name}</dd>
            <dt>Email:</dt>
            <dd>{user?.email}</dd>
            {user?.phone && (
              <>
                <dt>Phone:</dt>
                <dd>{user.phone}</dd>
              </>
            )}
            {user?.address && (
              <>
                <dt>Address:</dt>
                <dd>{user.address}</dd>
              </>
            )}
          </dl>
          <a href="/account/profile" className="btn">Edit Profile</a>
        </div>

        <div className="card">
          <h2>Quick Actions</h2>
          <ul>
            <li><a href="#book">Book an Appointment</a></li>
            <li><a href="#history">View Appointment History</a></li>
            <li><a href="#prescriptions">View Prescriptions</a></li>
            <li><a href="#messages">Messages</a></li>
          </ul>
        </div>
      </section>

      <style jsx>{`
        .dashboard {
          min-height: 100vh;
          background: #f5f7f2;
        }

        .dashboard-header {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white;
          padding: 2rem;
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .dashboard-header h1 {
          margin: 0;
        }

        .btn-logout {
          background: white;
          color: #667eea;
          border: none;
          padding: 0.75rem 1.5rem;
          border-radius: 4px;
          cursor: pointer;
          font-weight: 600;
          transition: background 0.3s;
        }

        .btn-logout:hover {
          background: #f0f0f0;
        }

        .dashboard-content {
          max-width: 1200px;
          margin: 2rem auto;
          padding: 0 1rem;
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
          gap: 2rem;
        }

        .card {
          background: white;
          padding: 1.5rem;
          border-radius: 8px;
          box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        }

        .card h2 {
          margin-bottom: 1.5rem;
          color: #333;
        }

        dl {
          margin-bottom: 1.5rem;
        }

        dt {
          font-weight: 600;
          color: #666;
          margin-top: 1rem;
        }

        dt:first-child {
          margin-top: 0;
        }

        dd {
          margin-left: 0;
          color: #333;
        }

        ul {
          list-style: none;
          padding: 0;
        }

        ul li {
          margin-bottom: 0.5rem;
        }

        ul a {
          color: #667eea;
          text-decoration: none;
        }

        ul a:hover {
          text-decoration: underline;
        }

        .btn {
          display: inline-block;
          margin-top: 1rem;
          padding: 0.75rem 1.5rem;
          background: #667eea;
          color: white;
          text-decoration: none;
          border-radius: 4px;
          font-weight: 600;
          transition: background 0.3s;
        }

        .btn:hover {
          background: #5568d3;
        }

        @media (max-width: 768px) {
          .dashboard-header {
            flex-direction: column;
            gap: 1rem;
            text-align: center;
          }

          .dashboard-content {
            grid-template-columns: 1fr;
          }
        }
      `}</style>
    </div>
  );
}
