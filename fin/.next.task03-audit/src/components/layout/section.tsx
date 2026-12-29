import type { ComponentPropsWithoutRef } from "react";
import { Container } from "./container";

type SectionProps = ComponentPropsWithoutRef<"section"> & {
  spacing?: "compact" | "default" | "spacious";
  theme?: "light" | "dark";
  width?: "default" | "narrow" | "prose";
};

export function Section({ children, className, spacing = "default", theme, width, ...props }: SectionProps) {
  return (
    <section
      {...props}
      className={["site-section", className].filter(Boolean).join(" ")}
      data-spacing={spacing}
      data-theme={theme}
    >
      <Container width={width}>{children}</Container>
    </section>
  );
}
