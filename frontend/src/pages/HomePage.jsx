
import AppLayout from '../layouts/AppLayout'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import styles from './HomePage.module.css'
import StatusBadge from '../components/ui/StatusBadge'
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

        <Card>
          <div className={styles.welcomeContent}>
            <div className={styles.panelMark}>WI</div>

            <div>
              <h2>Your workspace foundation is ready.</h2>
              <p>
                This is the central workspace for managing operational
                activities, tracking execution, recording outcomes and
                reviewing organizational performance.
              </p>

              <div className={styles.buttonGroup}>
                <Button size="md">
                  Primary button
                </Button>

                <Button variant="secondary" size="md">
                  Secondary button
                </Button>

                <Button variant="outline" size="md">
                  Outline button
                </Button>
              </div>
            </div>
          </div>
        </Card>

        <Card>
        <h2>Work status components</h2>

        <div className={styles.statusPreview}>
            <StatusBadge status="DRAFT" />
            <StatusBadge status="PLANNED" />
            <StatusBadge status="IN_PROGRESS" />
            <StatusBadge status="PARTIALLY_COMPLETED" />
            <StatusBadge status="BLOCKED" />
            <StatusBadge status="DEFERRED" />
            <StatusBadge status="COMPLETED" />
            <StatusBadge status="REVIEWED" />
            <StatusBadge status="ARCHIVED" />
            <StatusBadge status="CANCELLED" />
        </div>
        </Card>

      </section>
    </AppLayout>
  )
}

export default HomePage
