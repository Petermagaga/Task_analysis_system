import { z } from 'zod'

const changePasswordSchema = z
  .object({
    current_password: z
      .string()
      .min(1, 'Current password is required.'),

    new_password: z
      .string()
      .min(12, 'New password must contain at least 12 characters.'),

    confirm_password: z
      .string()
      .min(1, 'Please confirm your new password.'),
  })
  .refine(
    (data) => data.new_password === data.confirm_password,
    {
      message: 'The new passwords do not match.',
      path: ['confirm_password'],
    },
  )

export default changePasswordSchema