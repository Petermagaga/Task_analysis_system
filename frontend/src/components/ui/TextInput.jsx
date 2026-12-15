
import { forwardRef, useId } from 'react'
import styles from './TextInput.module.css'

const TextInput = forwardRef(function TextInput(
  {
    id,
    name,
    label,
    type = 'text',
    hint,
    error,
    required = false,
    disabled = false,
    className = '',
    ...inputProps
  },
  ref,
) {
  const generatedId = useId()
  const inputId = id || name || generatedId

  const describedBy = [
    inputProps['aria-describedby'],
    hint ? `${inputId}-hint` : null,
    error ? `${inputId}-error` : null,
  ]
    .filter(Boolean)
    .join(' ') || undefined

  const inputClassName = [
    styles.input,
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

      <input
        {...inputProps}
        ref={ref}
        id={inputId}
        name={name}
        type={type}
        className={inputClassName}
        required={required}
        disabled={disabled}
        aria-invalid={error ? true : inputProps['aria-invalid']}
        aria-describedby={describedBy}
      />

      {hint && (
        <p id={`${inputId}-hint`} className={styles.hint}>
          {hint}
        </p>
      )}

      {error && (
        <p
          id={`${inputId}-error`}
          className={styles.error}
          role="alert"
        >
          {error}
        </p>
      )}
    </div>
  )
})

export default TextInput
