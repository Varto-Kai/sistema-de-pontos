import * as React from "react"

import { cn } from "@/lib/utils"

const Input = React.forwardRef<HTMLInputElement, React.ComponentProps<"input">>(
  ({ className, type, ...props }, ref) => {
    return (
      <input
        type={type}
        className={cn(
          "flex h-11 w-full rounded-[var(--r-sm)] border border-[var(--p-line-strong)] bg-[var(--p-card)] px-3.5 py-2 text-base text-[var(--p-ink)] ring-offset-[var(--p-bg)] file:border-0 file:bg-transparent file:text-sm file:font-medium file:text-[var(--p-ink)] placeholder:text-[var(--p-muted)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)] focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 md:text-sm",
          className
        )}
        ref={ref}
        {...props}
      />
    )
  }
)
Input.displayName = "Input"

export { Input }
