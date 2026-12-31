import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import Layout from './components/Layout'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import WasteManagementPage from './pages/WasteManagementPage'
import WasteClassificationPage from './pages/WasteClassificationPage'
import AIAssistantPage from './pages/AIAssistantPage'
import AIReportsPage from './pages/AIReportsPage'
import RecyclingRecommendationsPage from './pages/RecyclingRecommendationsPage'
import DataAnalyticsPage from './pages/DataAnalyticsPage'
import DatasetETLPage from './pages/DatasetETLPage'
import SettingsPage from './pages/SettingsPage'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route path="/" element={<DashboardPage />} />
            <Route path="/waste" element={<WasteManagementPage />} />
            <Route path="/classify" element={<WasteClassificationPage />} />
            <Route path="/assistant" element={<AIAssistantPage />} />
            <Route path="/reports" element={<AIReportsPage />} />
            <Route path="/recommendations" element={<RecyclingRecommendationsPage />} />
            <Route path="/analytics" element={<DataAnalyticsPage />} />
            <Route path="/etl" element={<DatasetETLPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
