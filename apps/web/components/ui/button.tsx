import * as React from "react";
import {clsx} from "clsx";
import {twMerge} from "tailwind-merge";
export function Button({className,variant="primary",...props}:React.ButtonHTMLAttributes<HTMLButtonElement>&{variant?:"primary"|"secondary"|"danger"}){return <button {...props} className={twMerge(clsx("nx-button",variant,className))}/>}
