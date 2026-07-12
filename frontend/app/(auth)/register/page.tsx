"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import toast from "react-hot-toast";
import { Mail, Lock, User, Phone } from "lucide-react";
import { authApi } from "@/lib/api/auth";
import { useAuthStore } from "@/lib/stores/auth.store";
import Button from "@/components/ui/Button";
import Input from "@/components/ui/Input";

const schema = z.object({
  full_name: z.string().min(2, "Name must be at least 2 characters"),
  email: z.string().email("Enter a valid email"),
  password: z
    .string()
    .min(8, "Password must be at least 8 characters")
    .regex(/[A-Z]/, "Must contain an uppercase letter")
    .regex(/[0-9]/, "Must contain a number"),
  phone: z.string().optional(),
  role: z.enum(["citizen", "organization"]).default("citizen"),
});

type FormData = z.infer<typeof schema>;

export default function RegisterPage() {
  const router = useRouter();
  const { login } = useAuthStore();
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { role: "citizen" },
  });

  const onSubmit = async (data: FormData) => {
    setIsLoading(true);
    try {
      const res = await authApi.register(data);
      login(res.access_token, res.refresh_token, res.user);
      toast.success("Account created successfully!");
      router.push("/dashboard");
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } };
      toast.error(error?.response?.data?.detail || "Registration failed");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="card">
      <h2 className="text-xl font-semibold text-gray-900 mb-1">Create account</h2>
      <p className="text-sm text-gray-500 mb-6">Join RecoverBD today</p>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <Input
          label="Full name"
          type="text"
          placeholder="Your full name"
          leftIcon={<User size={16} />}
          error={errors.full_name?.message}
          required
          {...register("full_name")}
        />
        <Input
          label="Email address"
          type="email"
          placeholder="you@example.com"
          leftIcon={<Mail size={16} />}
          error={errors.email?.message}
          required
          {...register("email")}
        />
        <Input
          label="Password"
          type="password"
          placeholder="Min 8 chars, 1 uppercase, 1 number"
          leftIcon={<Lock size={16} />}
          error={errors.password?.message}
          required
          {...register("password")}
        />
        <Input
          label="Phone (optional)"
          type="tel"
          placeholder="+8801XXXXXXXXX"
          leftIcon={<Phone size={16} />}
          error={errors.phone?.message}
          {...register("phone")}
        />

        {/* Role selector */}
        <div>
          <label className="label">Account type</label>
          <div className="grid grid-cols-2 gap-3 mt-1">
            {(["citizen", "organization"] as const).map((role) => (
              <label
                key={role}
                className="relative flex items-center gap-2 p-3 border rounded-lg cursor-pointer hover:bg-gray-50 transition-colors"
              >
                <input
                  type="radio"
                  value={role}
                  className="text-primary-600"
                  {...register("role")}
                />
                <span className="text-sm font-medium text-gray-700 capitalize">
                  {role}
                </span>
              </label>
            ))}
          </div>
        </div>

        <Button
          type="submit"
          className="w-full"
          isLoading={isLoading}
          size="lg"
        >
          Create account
        </Button>
      </form>

      <p className="text-center text-sm text-gray-500 mt-6">
        Already have an account?{" "}
        <Link href="/login" className="text-primary-600 font-medium hover:underline">
          Sign in
        </Link>
      </p>
    </div>
  );
}
