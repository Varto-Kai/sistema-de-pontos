import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-[var(--r-sm)] border px-2.5 py-0.5 font-mono text-[11px] font-medium tracking-[0.04em] transition-colors focus:outline-none focus:ring-2 focus:ring-[var(--p-accent)] focus:ring-offset-2",
  {
    variants: {
      variant: {
        default:
          "border-[var(--p-line-strong)] bg-[var(--p-surface)] text-[var(--p-ink)]",
        secondary:
          "border-[var(--p-line)] bg-transparent text-[var(--p-muted)]",
        destructive:
          "border-[var(--danger)]/35 bg-transparent text-[var(--danger)]",
        outline:
          "border-[var(--p-line-strong)] text-[var(--p-ink)]",
        seal:
          "border-[var(--p-seal)]/40 bg-transparent text-[var(--p-seal)]",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <div className={cn(badgeVariants({ variant }), className)} {...props} />
  )
}

export { Badge, badgeVariants }
