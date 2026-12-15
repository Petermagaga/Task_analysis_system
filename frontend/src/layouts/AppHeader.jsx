
import { Menu } from 'lucide-react'
import styles from './AppHeader.module.css'

function AppHeader({ onMenuClick }) {
  return (
    <header className={styles.header}>
      <div className={styles.headerLeft}>
        <button
          type="button"
          className={styles.menuButton}
          onClick={onMenuClick}
          aria-label="Open navigation"
        >
          <Menu size={21} />
        </button>

        <div className={styles.heading}>
          <span>WORKSPACE</span>
          <strong>Operations overview</strong>
        </div>
      </div>

      <div className={styles.headerRight}>
        <span className={styles.statusDot} />
        <span>Frontend preview</span>
      </div>
    </header>
  )
}

export default AppHeader
