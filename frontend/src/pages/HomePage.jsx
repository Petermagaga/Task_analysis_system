
import AppLayout from '../layouts/AppLayout'
import styles from './HomePage.module.css'

function HomePage() {
  return (
    <AppLayout>
      <section className={styles.page}>
        <div className={styles.pageHeading}>
          <div>
            <p className={styles.eyebrow}>OVERVIEW</p>
            <h1>Dashboard</h1>
            <p className={styles.description}>
              Welcome to your workforce operations workspace.
            </p>
          </div>

          <span className={styles.previewLabel}>
            Initial setup
          </span>
        </div>

        <div className={styles.welcomePanel}>
          <div className={styles.panelMark}>WI</div>

          <div>
            <h2>Your workspace foundation is ready.</h2>
            <p>
              This is the central workspace for managing operational
              activities, tracking execution, recording outcomes and
              reviewing organizational performance.
            </p>
          </div>
        </div>
      </section>
    </AppLayout>
  )
}

export default HomePage
