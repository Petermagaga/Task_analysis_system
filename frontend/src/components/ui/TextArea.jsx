
import { forwardRef, useId } from 'react'
import styles from './TextArea.module.css'

const TextArea = forwardRef(function TextArea(
  {
    id,
    name,
    label,
    hint,
    error,
    required = false,
    disabled = false,
    rows = 4,
    className = '',
    ...textareaProps
  },
  ref,
) {
  const generatedId = useId()
  const inputId = id || name || generatedId

  const describedBy = [
    textareaProps['aria-describedby'],
    hint ? `${inputId}-hint` : null,
    error ? `${inputId}-error` : null,
  ]
    .filter(Boolean)
    .join(' ') || undefined

  const textareaClass = [
    styles.textarea,
    error ? styles.invalid : '',
    className,
  ].filter(Boolean).join(' ')

  return (
    <div className={styles.field}>
      {label && (
        <label className={styles.label} htmlFor={inputId}>
          {label}
          {required && <span className={styles.required}> *</span>}
        </label>
      )}

      <textarea
        {...textareaProps}
        ref={ref}
        id={inputId}
        name={name}
        rows={rows}
        className={textareaClass}
        required={required}
        disabled={disabled}
        aria-invalid={error ? true : textareaProps['aria-invalid']}
        aria-describedby={describedBy}
      />

      {hint && (
        <p id={`${inputId}-hint`} className={styles.hint}>
          {hint}
        </p>
      )}

      {error && (
        <p id={`${inputId}-error`} className={styles.error} role="alert">
          {error}
        </p>
      )}
    </div>
  )
})

export default TextArea
