// src/router/AppRouter.tsx

import { AuthProvider } from '@/contexts/AuthContext';
import Layout from '@/layouts/AppLayout';
import AboutPage from '@/pages/AboutPage';
import AuthPage from '@/pages/AuthPage';
import ContactPage from '@/pages/ContactPage';

import FeedbackPage from '@/pages/FeedbackPage';
import HomePage from '@/pages/HomePage';

import MyScenariosPage from '@/pages/MyScenariosPage';
import NotFoundPage from '@/pages/NotFoundPage';
import ScenarioPage from '@/pages/ScenarioPage';
import NotificationSettings from '@/pages/NotificationSettings';
import { BlockAuthedFor, RequireAuth, RequireTokenNoUser } from '@/router/RouteGuards';
import { createBrowserRouter, Navigate, RouterProvider } from 'react-router-dom';
import UserInfoPage from '../pages/UserInfoPage';
import HistoryPage from '@/pages/UserSessionHistory';
import DiaryPage from '@/pages/DiaryPage';

const router = createBrowserRouter([
  {
    path: '/auth',
    element: (
      <AuthProvider>
        <BlockAuthedFor>
          <AuthPage />
        </BlockAuthedFor>
      </AuthProvider>
    ),
  },

  {
    path: '/user-info',
    element: (
      <AuthProvider>
        <RequireTokenNoUser>
          <UserInfoPage />
        </RequireTokenNoUser>
      </AuthProvider>
    ),
  },
  {
    path: '/',
    element: (
      <AuthProvider>
        <RequireAuth>
          <Layout />
        </RequireAuth>
      </AuthProvider>
    ),
    children: [
      {
        index: true,
        element: <HomePage />,
      },
      {
        path: 'about',
        element: <AboutPage />,
      },
      {
        path: 'contact',
        element: <ContactPage />,
      },
      {
        path: 'learning-path',
        element: <Navigate to="/" replace />,
      },
      {
        path: 'diary',
        element: <DiaryPage />,
      },
      {
        path: 'favorites',
        element: <Navigate to="/" replace />,
      },
      {
        path: 'settings',
        element: <Navigate to="/" replace />,
      },
      {
        path: 'settings/notifications',
        element: <NotificationSettings />,
      },
      {
        path: 'my-scenarios',
        element: <MyScenariosPage />,
      },



      {
        path: '/history',
        element: <HistoryPage />,
      },
    ],
  },
  {
    path: '/scenario/:id',
    element: <ScenarioPage />,
  },
  {
    path: '/feedback/:id',
    element: <FeedbackPage />,
  },
  {
    path: '*',
    element: <NotFoundPage />,
  }

]);

export default function AppRouter() {
  return <RouterProvider router={router} />;
}