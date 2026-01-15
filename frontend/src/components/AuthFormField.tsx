import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";

interface AuthFormFieldProps {
    label: string;
    id: string;
    type: string;
    autoComplete?: string;
}

export function AuthFormField({ label, id, type, autoComplete }: AuthFormFieldProps) {
    const [showPassword, setShowPassword] = useState(false);
    const isPasswordField = type === "password";
    const inputType = isPasswordField && showPassword ? "text" : type;

    return (
        <div className="space-y-2">
            <label
                htmlFor={id}
                className="block text-sm font-medium text-black"
            >
                {label}
            </label>
            <div className="relative mt-1">
                <input
                    id={id}
                    type={inputType}
                    autoComplete={autoComplete}
                    className="block w-full rounded-lg border border-gray-300 bg-white px-4 py-3 text-black shadow-sm focus:outline-none focus:border-orange-500 focus:ring-orange-500 sm:text-sm"
                    required
                />
                {isPasswordField && (
                    <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-200 focus:outline-none focus:text-gray-200 transition-colors duration-200"
                        aria-label={showPassword ? "Hide password" : "Show password"}
                    >
                        {showPassword ? (
                            <EyeOff className="w-5 h-5" />
                        ) : (
                            <Eye className="w-5 h-5" />
                        )}
                    </button>
                )}
            </div>
        </div>
    );
}
