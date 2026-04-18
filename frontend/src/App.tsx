/**
 * App — Root application component with routing.
 */

import { useState, useEffect } from 'react'
import { useAuthStore } from './stores/authStore'
import { AppLayout } from './components/AppLayout'
import { LoginPage } from './pages/LoginPage'
import { RegisterPage } from './pages/RegisterPage'
import { DashboardPage } from './pages/DashboardPage'
import { EntityPage } from './pages/EntityPage'
import { AgentsPage } from './pages/AgentsPage'
import { ChatPage } from './pages/ChatPage'
import { DocumentsPage } from './pages/DocumentsPage'
import { MenuAdminPage } from './pages/MenuAdminPage'
import { SchemaAdminPage } from './pages/SchemaAdminPage'

function App() {
  const { isAuthenticated, fetchUser } = useAuthStore()
  const [currentPath, setCurrentPath] = useState(window.location.pathname)

  useEffect(() => {
    if (isAuthenticated) {
      fetchUser()
    }
  }, [isAuthenticated])

  // Simple client-side router
  useEffect(() => {
    const handlePopState = () => setCurrentPath(window.location.pathname)
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

  const navigate = (path: string) => {
    window.history.pushState({}, '', path)
    setCurrentPath(path)
  }

  // Public routes
  if (!isAuthenticated) {
    if (currentPath === '/register') {
      return <RegisterPage onNavigate={navigate} />
    }
    return <LoginPage onNavigate={navigate} />
  }

  // Route resolution
  const renderPage = () => {
    if (currentPath === '/' || currentPath === '/dashboard') {
      return <DashboardPage />
    }
    if (currentPath === '/admin/menus') {
      return <MenuAdminPage />
    }
    if (currentPath === '/admin/schemas') {
      return <SchemaAdminPage />
    }
    if (currentPath === '/agents') {
      return <AgentsPage />
    }
    if (currentPath === '/chat') {
      return <ChatPage />
    }
    if (currentPath === '/documents') {
      return <DocumentsPage />
    }
    if (currentPath.startsWith('/entities/')) {
      const entityName = currentPath.split('/entities/')[1]
      return <EntityPage entityName={entityName} />
    }
    return <DashboardPage />
  }

  return (
    <AppLayout currentPath={currentPath} onNavigate={navigate}>
      {renderPage()}
    </AppLayout>
  )
}

export default App
