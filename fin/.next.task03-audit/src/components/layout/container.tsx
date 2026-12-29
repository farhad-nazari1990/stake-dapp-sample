import type { ComponentPropsWithoutRef } from "react";

type ContainerProps = ComponentPropsWithoutRef<"div"> & {
  width?: "default" | "narrow" | "prose";
};

export function Container({ width = "default", className, ...props }: ContainerProps) {
  return (
    <div
      {...props}
      className={["site-container", className].filter(Boolean).join(" ")}
      data-width={width}
    />
  );
}
