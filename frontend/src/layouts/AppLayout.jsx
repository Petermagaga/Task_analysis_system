
import { useState } from 'react'
import AppSidebar from './AppSidebar'
import AppHeader from './AppHeader'
import styles from './AppLayout.module.css'

function AppLayout({ children }) {
  const [isSidebarOpen, setIsSidebarOpen] = useState(false)

  const closeSidebar = () => setIsSidebarOpen(false)

  return (
    <div className={styles.layout}>
      <AppSidebar
        isOpen={isSidebarOpen}
        onClose={closeSidebar}
      />

      <div className={styles.contentRegion}>
        <AppHeader
          onMenuClick={() => setIsSidebarOpen(true)}
        />

        <main className={styles.mainContent}>
          {children}
        </main>
      </div>
    </div>
  )
}

export default AppLayout
