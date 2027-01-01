
import AppLayout from '../../../layouts/AppLayout'
import Card from '../../../components/ui/Card'
import StatusBadge from '../../../components/ui/StatusBadge'
import useWorkItems from '../../work-items/hooks/useWorkItems'
import styles from './DashboardPage.module.css'

function DashboardPage() {
  const {
    data,
    isLoading,
    isError,
    error,
    refetch,
  } = useWorkItems()

  // Support both standard DRF pagination and an unpaginated list.
  const workItems = Array.isArray(data)
    ? data
    : data?.results ?? []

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
              <h2>My work items</h2>
              <p>Your planned and ongoing activities.</p>
            </div>
          </div>

          <Card>
            {isLoading && (
              <div className={styles.emptyState}>
                <p>Loading your work items...</p>
              </div>
            )}

            {isError && (
              <div className={styles.emptyState}>
                <h3>Unable to load work items</h3>

                <p>
                  {error?.response?.data?.detail ||
                    error?.message ||
                    'Something went wrong while retrieving your work items.'}
                </p>

                <button type="button" onClick={() => refetch()}>
                  Try again
                </button>
              </div>
            )}

            {!isLoading && !isError && workItems.length === 0 && (
              <div className={styles.emptyState}>
                <h3>No work items recorded yet</h3>

                <p>
                  Your planned activities will appear here
                  once they have been recorded.
                </p>
              </div>
            )}

            {!isLoading && !isError && workItems.length > 0 && (
              <div>
                {workItems.map((item) => (
                  <article key={item.id}>
                    <h3>{item.title}</h3>

                    {item.description && (
                      <p>{item.description}</p>
                    )}

                    <StatusBadge status={item.status} />
                  </article>
                ))}
              </div>
            )}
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
              <h3>No accomplishments displayed yet</h3>

              <p>
                Confirmed work outcomes will appear here
                once we integrate the outcomes API.
              </p>
            </div>
          </Card>
        </section>
      </section>
    </AppLayout>
  )
}

export default DashboardPage
