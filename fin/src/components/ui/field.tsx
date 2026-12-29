import { cloneElement, useId, type ComponentPropsWithRef, type ReactElement } from "react";

type InputProps = ComponentPropsWithRef<"input">;

export function Input({ className, ...props }: InputProps) {
  return <input {...props} className={["ui-input", className].filter(Boolean).join(" ")} />;
}

type FieldProps = {
  label: string;
  help?: string;
  error?: string;
  children: ReactElement<InputProps>;
};

export function Field({ label, help, error, children }: FieldProps) {
  const generatedId = useId();
  const id = children.props.id ?? generatedId;
  const helpId = `${id}-help`;
  const errorId = `${id}-error`;
  const describedBy = [children.props["aria-describedby"], help && helpId, error && errorId]
    .filter(Boolean).join(" ");

  return (
    <div className="ui-field">
      <label className="type-label" htmlFor={id}>{label}</label>
      {cloneElement(children, {
        id,
        "aria-describedby": describedBy || undefined,
        "aria-invalid": error ? true : children.props["aria-invalid"],
      })}
      {help && <p className="ui-field-help type-caption" id={helpId}>{help}</p>}
      {error && <p className="ui-field-error type-caption" id={errorId}>{error}</p>}
    </div>
  );
}
