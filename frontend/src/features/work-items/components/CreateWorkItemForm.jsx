import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'

import Button from '../../../components/ui/Button'
import Card from '../../../components/ui/Card'
import TextInput from '../../../components/ui/TextInput'
import TextArea from '../../../components/ui/TextArea'
import SelectInput from '../../../components/ui/SelectInput'

import useCreateWorkItem from '../hooks/useCreateWorkItem'
import workItemSchema from '../schemas/workItemSchema'

import styles from './CreateWorkItemForm.module.css'

const workTypeOptions = [
  { value: 'TASK', label: 'Task' },
  { value: 'MEETING', label: 'Meeting' },
  { value: 'ROUTINE', label: 'Routine' },
  { value: 'SUPPORT', label: 'Support' },
  { value: 'TRAINING', label: 'Training' },
  { value: 'PROJECT', label: 'Project' },
  { value: 'INCIDENT', label: 'Incident' },
  { value: 'OTHER', label: 'Other' },
]

const defaultValues = {
  title: '',
  description: '',
  work_type: 'TASK',
  planned_at: '',
  due_at: '',
}

function getServerError(error, setError) {
  const data = error.response?.data

  if (!data) {
    return 'Unable to connect to the server. Please try again.'
  }

  const fields = [
    'title',
    'description',
    'work_type',
    'planned_at',
    'due_at',
  ]

  let hasFieldError = false

  fields.forEach((field) => {
    const message = data[field]

    if (Array.isArray(message) && message.length > 0) {
      setError(field, {
        type: 'server',
        message: message[0],
      })

      hasFieldError = true
    } else if (typeof message === 'string') {
      setError(field, {
        type: 'server',
        message,
      })

      hasFieldError = true
    }
  })

  if (hasFieldError) {
    return ''
  }

  if (data.detail) {
    return data.detail
  }

  return 'Unable to create work item. Please review your information.'
}

function CreateWorkItemForm() {
  const createWorkItem = useCreateWorkItem()

  const [serverError, setServerError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: {
      errors,
      isSubmitting,
    },
  } = useForm({
    resolver: zodResolver(workItemSchema),
    defaultValues,
  })

  async function onSubmit(values) {
    setServerError('')
    setSuccessMessage('')

    const payload = {
      title: values.title,
      description: values.description,
      work_type: values.work_type,
      planned_at: new Date(values.planned_at).toISOString(),
      due_at: values.due_at
        ? new Date(values.due_at).toISOString()
        : null,
    }

    try {
      await createWorkItem.mutateAsync(payload)

      reset(defaultValues)

      setSuccessMessage('Work item created successfully.')
    } catch (error) {
      setServerError(getServerError(error, setError))
    }
  }

  const isBusy = isSubmitting || createWorkItem.isPending

  return (
    <Card padding="lg" className={styles.card}>
      <div className={styles.heading}>
        <p className={styles.eyebrow}>WORK PLANNING</p>

        <h2>Create work item</h2>

        <p>
          Record an activity you intend to perform.
          You can update its progress during execution.
        </p>
      </div>

      <form
        className={styles.form}
        onSubmit={handleSubmit(onSubmit)}
        noValidate
      >
        <TextInput
          label="Work item title"
          name="title"
          placeholder="e.g. Repair stitching machine"
          required
          disabled={isBusy}
          error={errors.title?.message}
          {...register('title')}
        />

        <TextArea
          label="Description"
          name="description"
          placeholder="Describe the planned activity..."
          rows={4}
          disabled={isBusy}
          error={errors.description?.message}
          {...register('description')}
        />

        <SelectInput
          label="Work type"
          name="work_type"
          options={workTypeOptions}
          required
          disabled={isBusy}
          error={errors.work_type?.message}
          {...register('work_type')}
        />

        <div className={styles.dateGrid}>
          <TextInput
            label="Planned date and time"
            name="planned_at"
            type="datetime-local"
            required
            disabled={isBusy}
            error={errors.planned_at?.message}
            {...register('planned_at')}
          />

          <TextInput
            label="Due date and time"
            name="due_at"
            type="datetime-local"
            disabled={isBusy}
            error={errors.due_at?.message}
            {...register('due_at')}
          />
        </div>

        <p className={styles.fieldHint}>
          The due date is optional. If provided, it must not
          be earlier than the planned date.
        </p>

        {serverError && (
          <div className={styles.serverError} role="alert">
            {serverError}
          </div>
        )}

        {successMessage && (
          <div className={styles.successMessage} role="status">
            {successMessage}
          </div>
        )}

        <div className={styles.actions}>
          <Button
            type="submit"
            loading={isBusy}
            disabled={isBusy}
          >
            Create work item
          </Button>
        </div>
      </form>

      <p className={styles.note}>
        Newly created work items are saved as drafts.
        Creating a work item does not confirm that the work
        has been completed.
      </p>
    </Card>
  )
}

export default CreateWorkItemForm