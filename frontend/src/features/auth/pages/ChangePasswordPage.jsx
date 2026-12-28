import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useNavigate } from 'react-router-dom'

import Button from '../../../components/ui/Button'
import Card from '../../../components/ui/Card'
import TextInput from '../../../components/ui/TextInput'

import { changePassword } from '../api/authApi'
import changePasswordSchema from '../schemas/changePasswordSchema'
import useAuth from '../hooks/useAuth'

import styles from './ChangePasswordPage.module.css'

function getPasswordError(error) {
  const data = error.response?.data

  if (data?.detail) {
    return data.detail
  }

  if (data?.current_password?.length) {
    return data.current_password[0]
  }

  if (data?.new_password?.length) {
    return data.new_password[0]
  }

  if (!error.response) {
    return 'Unable to connect to the server. Please try again.'
  }

  return 'Unable to change your password. Please check your details.'
}

function ChangePasswordPage() {
  const navigate = useNavigate()
  const { logout } = useAuth()
  const [serverError, setServerError] = useState('')

  const {
    register,
    handleSubmit,
    formState: {
      errors,
      isSubmitting,
    },
  } = useForm({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: {
      current_password: '',
      new_password: '',
      confirm_password: '',
    },
  })

  async function onSubmit(values) {
    setServerError('')

    try {
      await changePassword({
        current_password: values.current_password,
        new_password: values.new_password,
      })

      logout()

      navigate('/login', {
        replace: true,
        state: {
          message: 'Your password has been changed. Please sign in using your new password.',
        },
      })
    } catch (error) {
      setServerError(getPasswordError(error))
    }
  }

  return (
    <main className={styles.page}>
      <section className={styles.section}>
        <div className={styles.brand}>
          <div className={styles.brandMark}>WI</div>

          <div>
            <p className={styles.brandName}>WorkFlow Intelligence</p>
            <p className={styles.brandDescription}>
              Workforce Operations & Performance Intelligence
            </p>
          </div>
        </div>

        <Card className={styles.card} padding="lg">
          <div className={styles.heading}>
            <p className={styles.eyebrow}>ACCOUNT SECURITY</p>
            <h1>Change your password</h1>
            <p>
              You must set a new password before continuing
              to your workforce workspace.
            </p>
          </div>

          <form
            className={styles.form}
            onSubmit={handleSubmit(onSubmit)}
            noValidate
          >
            <TextInput
              label="Current password"
              name="current_password"
              type="password"
              autoComplete="current-password"
              required
              disabled={isSubmitting}
              error={errors.current_password?.message}
              {...register('current_password')}
            />

            <TextInput
              label="New password"
              name="new_password"
              type="password"
              autoComplete="new-password"
              hint="Use at least 12 characters and choose a password that is difficult to guess."
              required
              disabled={isSubmitting}
              error={errors.new_password?.message}
              {...register('new_password')}
            />

            <TextInput
              label="Confirm new password"
              name="confirm_password"
              type="password"
              autoComplete="new-password"
              required
              disabled={isSubmitting}
              error={errors.confirm_password?.message}
              {...register('confirm_password')}
            />

            {serverError && (
              <div className={styles.serverError} role="alert">
                {serverError}
              </div>
            )}

            <Button
              type="submit"
              fullWidth
              loading={isSubmitting}
              disabled={isSubmitting}
            >
              Change password
            </Button>
          </form>
        </Card>
      </section>
    </main>
  )
}

export default ChangePasswordPage