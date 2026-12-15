
import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  ClipboardList,
  Clock,
  CheckCircle2,
  Users,
  Building2,
  FileText,
  X,
} from 'lucide-react'

import styles from './AppSidebar.module.css'

const navigationSections = [
  {
    title: 'Overview',
    items: [
      { label: 'Dashboard', to: '/', icon: LayoutDashboard },
    ],
  },
  {
    title: 'Work management',
    items: [
      { label: 'Work items', icon: ClipboardList },
      { label: 'Executions', icon: Clock },
      { label: 'Outcomes', icon: CheckCircle2 },
    ],
  },
  {
    title: 'Organization',
    items: [
      { label: 'Employees', icon: Users },
      { label: 'Departments', icon: Building2 },
    ],
  },
  {
    title: 'Insights',
    items: [
      { label: 'Reports', icon: FileText },
    ],
  },
]

function AppSidebar({ isOpen, onClose }) {
  return (
    <>
      <div
        className={`${styles.backdrop} ${isOpen ? styles.backdropVisible : ''}`}
        onClick={onClose}
        aria-hidden="true"
      />

      <aside
        className={`${styles.sidebar} ${isOpen ? styles.sidebarOpen : ''}`}
        aria-label="Main navigation"
      >
        <div className={styles.brand}>
          <div className={styles.brandMark}>WI</div>

          <div className={styles.brandText}>
            <strong>Workforce</strong>
            <span>Intelligence</span>
          </div>

          <button
            type="button"
            className={styles.closeButton}
            onClick={onClose}
            aria-label="Close navigation"
          >
            <X size={20} />
          </button>
        </div>

        <nav className={styles.navigation}>
          {navigationSections.map((section) => (
            <div className={styles.navSection} key={section.title}>
              <p className={styles.sectionTitle}>{section.title}</p>

              {section.items.map((item) => {
                const Icon = item.icon

                return item.to ? (
                  <NavLink
                    key={item.label}
                    to={item.to}
                    end
                    onClick={onClose}
                    className={({ isActive }) =>
                      `${styles.navItem} ${isActive ? styles.active : ''}`
                    }
                  >
                    <Icon size={18} strokeWidth={1.8} />
                    <span>{item.label}</span>
                  </NavLink>
                ) : (
                  <div
                    key={item.label}
                    className={`${styles.navItem} ${styles.disabled}`}
                    aria-disabled="true"
                    title="This module has not been implemented yet"
                  >
                    <Icon size={18} strokeWidth={1.8} />
                    <span>{item.label}</span>
                    <span className={styles.comingSoon}>Soon</span>
                  </div>
                )
              })}
            </div>
          ))}
        </nav>

        <div className={styles.sidebarFooter}>
          <span>Operations & Performance Platform</span>
          <span>Frontend preview</span>
        </div>
      </aside>
    </>
  )
}

export default AppSidebar
