
import AppLayout from '../layouts/AppLayout'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import styles from './HomePage.module.css'
import StatusBadge from '../components/ui/StatusBadge'
import TextInput from '../components/ui/TextInput'
import TextArea from '../components/ui/TextArea'
import SelectInput from '../components/ui/SelectInput'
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

        <Card>
        <h2>Reusable form controls</h2>

        <div className={styles.inputPreview}>
            <TextInput
            label="Work item title"
            name="title"
            placeholder="e.g. Repair stitching machine"
            hint="Enter a clear description of the planned activity."
            required
            />

            <TextInput
            label="Employee email"
            name="email"
            type="email"
            placeholder="name@company.com"
            required
            />

            <TextInput
            label="Validation example"
            name="reference"
            defaultValue="INVALID"
            error="Please check this value."
            />
        </div>
        </Card>

        <Card>
        <h2>Additional form controls</h2>

        <div className={styles.inputPreview}>
            <TextArea
            label="Execution notes"
            name="executionNotes"
            placeholder="Describe the work performed..."
            hint="Record relevant observations about the activity."
            rows={4}
            />

            <SelectInput
            label="Work status"
            name="workStatus"
            placeholder="Choose a status"
            required
            options={[
                { value: 'PLANNED', label: 'Planned' },
                { value: 'IN_PROGRESS', label: 'In Progress' },
                { value: 'PARTIALLY_COMPLETED', label: 'Partially Completed' },
                { value: 'COMPLETED', label: 'Completed' },
                { value: 'DEFERRED', label: 'Deferred' },
            ]}
            />
        </div>
        </Card>

      </section>
    </AppLayout>
  )
}

export default HomePage
