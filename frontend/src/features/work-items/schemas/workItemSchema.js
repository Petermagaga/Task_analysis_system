import { z } from 'zod'

const workItemSchema = z
  .object({
    title: z
      .string()
      .trim()
      .min(1, 'Work item title is required.')
      .max(255, 'Title cannot exceed 255 characters.'),

    description: z
      .string()
      .trim(),

    work_type: z.enum([
      'TASK',
      'MEETING',
      'ROUTINE',
      'SUPPORT',
      'TRAINING',
      'PROJECT',
      'INCIDENT',
      'OTHER',
    ]),

    planned_at: z
      .string()
      .min(1, 'Planned date and time are required.'),

    due_at: z.string(),
  })
  .refine(
    (data) => {
      if (!data.due_at || !data.planned_at) {
        return true
      }

      return new Date(data.due_at) >= new Date(data.planned_at)
    },
    {
      message: 'Due date cannot be earlier than planned date.',
      path: ['due_at'],
    },
  )

export default workItemSchema