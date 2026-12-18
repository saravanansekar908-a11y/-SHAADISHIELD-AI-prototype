import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider, useAuth } from './context/AuthContext'
import { LandingPage } from './pages/LandingPage'
import { LoginPage } from './pages/LoginPage'
import { OrganizerLayout } from './layouts/OrganizerLayout'
import { GuestLayout } from './layouts/GuestLayout'
import { OverviewPage } from './pages/organizer/OverviewPage'
import { EventsPage } from './pages/organizer/EventsPage'
import { QRRegistrationPage } from './pages/organizer/QRRegistrationPage'
import { GuestsPage } from './pages/organizer/GuestsPage'
import { SeatAllocationPage } from './pages/organizer/SeatAllocationPage'
import { CommunicationCenterPage } from './pages/organizer/CommunicationCenterPage'
import { VoiceAnnouncementsPage } from './pages/organizer/VoiceAnnouncementsPage'
import { WeatherAlertsPage } from './pages/organizer/WeatherAlertsPage'
import { AttendancePage } from './pages/organizer/AttendancePage'
import { ReportsPage } from './pages/organizer/ReportsPage'
import { SettingsPage } from './pages/organizer/SettingsPage'
import { GuestRegisterPage } from './pages/guest/GuestRegisterPage'
import { GuestHomePage } from './pages/guest/GuestHomePage'
import { GuestSeatsPage } from './pages/guest/GuestSeatsPage'
import { GuestAnnouncementsPage } from './pages/guest/GuestAnnouncementsPage'
import { GuestVoicePage } from './pages/guest/GuestVoicePage'
import { GuestSchedulePage } from './pages/guest/GuestSchedulePage'
import { GuestProfilePage } from './pages/guest/GuestProfilePage'

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } },
})

const ProtectedOrganizer: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { organizer, loading } = useAuth()
  if (loading) return <div className="flex min-h-screen items-center justify-center bg-ivory text-sm text-slate-500">Loading ShaadiShield AI...</div>
  if (!organizer) return <Navigate to="/login" replace />
  return <>{children}</>
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register/:qrToken" element={<GuestRegisterPage />} />

            <Route
              path="/organizer"
              element={
                <ProtectedOrganizer>
                  <OrganizerLayout />
                </ProtectedOrganizer>
              }
            >
              <Route index element={<OverviewPage />} />
              <Route path="events" element={<EventsPage />} />
              <Route path="qr" element={<QRRegistrationPage />} />
              <Route path="guests" element={<GuestsPage />} />
              <Route path="seats" element={<SeatAllocationPage />} />
              <Route path="communications" element={<CommunicationCenterPage />} />
              <Route path="voice" element={<VoiceAnnouncementsPage />} />
              <Route path="weather" element={<WeatherAlertsPage />} />
              <Route path="attendance" element={<AttendancePage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>

            <Route path="/guest" element={<GuestLayout />}>
              <Route index element={<GuestHomePage />} />
              <Route path="seats" element={<GuestSeatsPage />} />
              <Route path="announcements" element={<GuestAnnouncementsPage />} />
              <Route path="voice" element={<GuestVoicePage />} />
              <Route path="schedule" element={<GuestSchedulePage />} />
              <Route path="profile" element={<GuestProfilePage />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  )
}

export default App
