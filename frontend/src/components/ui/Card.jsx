
import styles from './Card.module.css'

function Card({
  children,
  padding = 'md',
  className = '',
}) {
  const paddingClass = styles[padding] || styles.md

  return (
    <div className={`${styles.card} ${paddingClass} ${className}`}>
      {children}
    </div>
  )
}

export default Card
