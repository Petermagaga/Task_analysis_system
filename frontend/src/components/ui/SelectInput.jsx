
import { forwardRef, useId } from 'react'
import styles from './SelectInput.module.css'

const SelectInput = forwardRef(function SelectInput(
  {
    id,
    name,
    label,
    options = [],
    placeholder = 'Select an option',
    hint,
    error,
    required = false,
    disabled = false,
    className = '',
    ...selectProps
  },
  ref,
) {
  const generatedId = useId()
  const selectId = id || name || generatedId

  const describedBy = [
    selectProps['aria-describedby'],
    hint ? `${selectId}-hint` : null,
    error ? `${selectId}-error` : null,
  ]
    .filter(Boolean)
    .join(' ') || undefined

  const selectClass = [
    styles.select,
    error ? styles.invalid : '',
    className,
  ].filter(Boolean).join(' ')

  return (
    <div className={styles.field}>
      {label && (
        <label className={styles.label} htmlFor={selectId}>
          {label}
          {required && <span className={styles.required}> *</span>}
        </label>
      )}

      <select
        {...selectProps}
        ref={ref}
        id={selectId}
        name={name}
        className={selectClass}
        required={required}
        disabled={disabled}
        aria-invalid={error ? true : selectProps['aria-invalid']}
        aria-describedby={describedBy}
      >
        <option value="">{placeholder}</option>

        {options.map((option) => (
          <option
            key={option.value}
            value={option.value}
            disabled={option.disabled}
          >
            {option.label}
          </option>
        ))}
      </select>

      {hint && (
        <p id={`${selectId}-hint`} className={styles.hint}>
          {hint}
        </p>
      )}

      {error && (
        <p id={`${selectId}-error`} className={styles.error} role="alert">
          {error}
        </p>
      )}
    </div>
  )
})

export default SelectInput
