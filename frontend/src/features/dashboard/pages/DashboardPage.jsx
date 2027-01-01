
import AppLayout from '../../../layouts/AppLayout'
import Card from '../../../components/ui/Card'
import styles from './DashboardPage.module.css'

function DashboardPage() {
  return (
    <AppLayout>
      <section className={styles.page}>
        <header className={styles.pageHeading}>
          <div>
            <p className={styles.eyebrow}>WORKSPACE</p>

            <h1>My Dashboard</h1>

            <p className={styles.description}>
              Your daily work activities and operational progress.
            </p>
          </div>
        </header>

        <section className={styles.overview}>
          <Card>
            <div className={styles.welcomeContent}>
              <div className={styles.panelMark}>WI</div>

              <div>
                <h2>Welcome to your workspace</h2>

                <p>
                  Plan your activities, record work execution,
                  and confirm your accomplishments throughout
                  the working day.
                </p>
              </div>
            </div>
          </Card>
        </section>

        <section className={styles.activitySection}>
          <div className={styles.sectionHeading}>
            <div>
              <h2>Today's work</h2>
              <p>Your planned and ongoing activities.</p>
            </div>
          </div>

          <Card>
            <div className={styles.emptyState}>
              <h3>No activities to display yet</h3>

              <p>
                Your planned activities will appear here
                once they have been recorded.
              </p>
            </div>
          </Card>
        </section>

        <section className={styles.activitySection}>
          <div className={styles.sectionHeading}>
            <div>
              <h2>Recent accomplishments</h2>
              <p>Work outcomes recorded and confirmed by you.</p>
            </div>
          </div>

          <Card>
            <div className={styles.emptyState}>
              <h3>No accomplishments recorded yet</h3>

              <p>
                Confirmed work outcomes will appear here.
              </p>
            </div>
          </Card>
        </section>
      </section>
    </AppLayout>
  )
}

export default DashboardPage
