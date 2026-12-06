import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import RequireAuth from '@/components/RequireAuth'
import AuthPage from '@/pages/AuthPage'
import ChatPage from '@/pages/chat/ChatPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<AuthPage mode="login" />} />
        <Route path="/signup" element={<AuthPage mode="signup" />} />
        {['/', '/chat/:threadId', '/projects/:projectId', '/documents'].map((path) => (
          <Route
            key={path}
            path={path}
            element={
              <RequireAuth>
                <ChatPage />
              </RequireAuth>
            }
          />
        ))}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
