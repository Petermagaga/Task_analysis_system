
import styles from './Button.module.css'

function Button({
  children,
  variant = 'primary',
  size = 'md',
  type = 'button',
  disabled = false,
  loading = false,
  fullWidth = false,
  className = '',
  onClick,
}) {
  const variantClass = styles[variant] || styles.primary
  const sizeClass = styles[size] || styles.md

  const buttonClass = [
    styles.button,
    variantClass,
    sizeClass,
    fullWidth ? styles.fullWidth : '',
    className,
  ].filter(Boolean).join(' ')

  return (
    <button
      type={type}
      className={buttonClass}
      disabled={disabled || loading}
      aria-busy={loading}
      onClick={onClick}
    >
      {loading && (
        <span className={styles.spinner} aria-hidden="true" />
      )}

      {children}
    </button>
  )
}

export default Button
