
import styles from './StatusBadge.module.css'

const STATUS_CONFIG = {
  DRAFT: { label: 'Draft', tone: 'draft' },
  PLANNED: { label: 'Planned', tone: 'planned' },
  IN_PROGRESS: { label: 'In Progress', tone: 'progress' },
  PARTIALLY_COMPLETED: {
    label: 'Partially Completed',
    tone: 'partial',
  },
  BLOCKED: { label: 'Blocked', tone: 'blocked' },
  DEFERRED: { label: 'Deferred', tone: 'deferred' },
  COMPLETED: { label: 'Completed', tone: 'completed' },
  REVIEWED: { label: 'Reviewed', tone: 'reviewed' },
  ARCHIVED: { label: 'Archived', tone: 'archived' },
  CANCELLED: { label: 'Cancelled', tone: 'cancelled' },
}

function StatusBadge({ status, size = 'md', className = '' }) {
  const normalizedStatus =
    typeof status === 'string' ? status.trim().toUpperCase() : ''

  const config = STATUS_CONFIG[normalizedStatus] ?? {
    label: normalizedStatus
      ? normalizedStatus.replaceAll('_', ' ')
      : 'Unknown',
    tone: 'unknown',
  }

  const sizeClass = size === 'sm' ? styles.sm : styles.md

  const badgeClass = [
    styles.badge,
    styles[config.tone],
    sizeClass,
    className,
  ].filter(Boolean).join(' ')

  return (
    <span className={badgeClass}>
      {config.label}
    </span>
  )
}

export default StatusBadge
