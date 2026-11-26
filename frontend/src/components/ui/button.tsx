import * as React from "react"
import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-full text-sm font-medium ring-offset-background transition-[transform,background-color,border-color,color] duration-[var(--m-in)] ease-[var(--m-ease)] hover:-translate-y-px active:translate-y-px active:duration-[var(--m-press)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)] focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 disabled:hover:translate-y-0 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0 cursor-pointer",
  {
    variants: {
      variant: {
        default:
          "bg-[var(--p-action)] text-[var(--p-action-ink)] hover:opacity-90",
        destructive:
          "bg-[var(--danger)] text-white dark:text-[#0E100D] hover:opacity-90",
        outline:
          "border border-[var(--p-line-strong)] bg-transparent text-[var(--p-ink)] hover:bg-[var(--p-surface)]",
        secondary:
          "bg-[var(--p-surface)] text-[var(--p-ink)] border border-[var(--p-line)] hover:border-[var(--p-line-strong)]",
        ghost:
          "text-[var(--p-ink)] hover:bg-[var(--p-surface)]",
        seal:
          "bg-[var(--p-seal)] text-white dark:text-[#0E100D] hover:opacity-90",
        link:
          "text-[var(--p-accent)] underline-offset-4 hover:underline hover:translate-y-0",
      },
      size: {
        default: "h-11 px-5 py-2",
        sm: "h-9 px-4 text-xs",
        lg: "h-12 px-7 text-base",
        icon: "h-11 w-11",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
)

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button"
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    )
  }
)
Button.displayName = "Button"

export { Button, buttonVariants }
