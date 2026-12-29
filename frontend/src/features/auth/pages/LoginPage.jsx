
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useNavigate, useLocation } from 'react-router-dom'

import Button from '../../../components/ui/Button'
import Card from '../../../components/ui/Card'
import TextInput from '../../../components/ui/TextInput'

import useAuth from '../hooks/useAuth'
import loginSchema from '../schemas/loginSchema'

import styles from './LoginPage.module.css'

function getLoginError(error) {
  const data = error.response?.data

  if (data?.detail) {
    return data.detail
  }

  if (data?.non_field_errors?.length) {
    return data.non_field_errors[0]
  }

  if (error.response?.status === 401) {
    return 'Invalid username or password.'
  }

  if (!error.response) {
    return 'Unable to connect to the server. Please try again.'
  }

  return 'Login failed. Please try again.'
}

function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { login } = useAuth()

  const [serverError, setServerError] = useState('')

  const successMessage = location.state?.message

  const {
    register,
    handleSubmit,
    formState: {
      errors,
      isSubmitting,
    },
  } = useForm({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      username: '',
      password: '',
    },
  })

  async function onSubmit(credentials) {
    setServerError('')

    try {
      const user = await login(credentials)

      if (user.must_change_password) {
        navigate('/change-password', { replace: true })
        return
      }

      navigate('/', { replace: true })
    } catch (error) {
      setServerError(getLoginError(error))
    }
  }

  return (
    <main className={styles.page}>
      <section className={styles.loginSection}>
        <div className={styles.brand}>
          <div className={styles.brandMark}>WI</div>

          <div>
            <p className={styles.brandName}>WorkFlow Intelligence</p>
            <p className={styles.brandDescription}>
              Workforce Operations & Performance Intelligence
            </p>
          </div>
        </div>

        <Card className={styles.loginCard} padding="lg">
          <div className={styles.heading}>
            <p className={styles.eyebrow}>WELCOME BACK</p>
            <h1>Sign in to your workspace</h1>
            <p>
              Enter your account credentials to continue.
            </p>
          </div>

          {successMessage && (
            <div
              className={styles.successMessage}
              role="status"
            >
              {successMessage}
            </div>
          )}

          <form
            className={styles.form}
            onSubmit={handleSubmit(onSubmit)}
            noValidate
          >
            <TextInput
              label="Username"
              name="username"
              placeholder="Enter your username"
              autoComplete="username"
              required
              disabled={isSubmitting}
              error={errors.username?.message}
              {...register('username')}
            />

            <TextInput
              label="Password"
              name="password"
              type="password"
              placeholder="Enter your password"
              autoComplete="current-password"
              required
              disabled={isSubmitting}
              error={errors.password?.message}
              {...register('password')}
            />

            {serverError && (
              <div
                className={styles.serverError}
                role="alert"
              >
                {serverError}
              </div>
            )}

            <Button
              type="submit"
              fullWidth
              loading={isSubmitting}
              disabled={isSubmitting}
            >
              Sign in
            </Button>
          </form>

          <p className={styles.securityNote}>
            Your access is managed by your organization's
            workforce administrator.
          </p>
        </Card>

        <footer className={styles.footer}>
          WorkFlow Intelligence
        </footer>
      </section>
    </main>
  )
}

export default LoginPage
