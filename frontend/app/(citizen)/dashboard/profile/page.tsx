"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import toast from "react-hot-toast";
import { useAuthStore } from "@/lib/stores/auth.store";
import { authApi } from "@/lib/api/auth";
import Card, { CardHeader, CardTitle } from "@/components/ui/Card";
import Button from "@/components/ui/Button";
import Input from "@/components/ui/Input";
import Avatar from "@/components/ui/Avatar";

const profileSchema = z.object({
  full_name: z.string().min(2, "Name must be at least 2 characters"),
  phone: z.string().optional(),
  bio: z.string().max(500).optional(),
  address: z.string().optional(),
  division: z.string().optional(),
  district: z.string().optional(),
});

type ProfileForm = z.infer<typeof profileSchema>;

export default function ProfilePage() {
  const { user, setUser } = useAuthStore();
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      full_name: user?.full_name ?? "",
      phone: user?.phone ?? "",
      bio: user?.bio ?? "",
      address: user?.address ?? "",
      division: user?.division ?? "",
      district: user?.district ?? "",
    },
  });

  const onSubmit = async (data: ProfileForm) => {
    setIsLoading(true);
    try {
      const updated = await authApi.updateProfile(data);
      setUser(updated);
      toast.success("Profile updated successfully!");
    } catch {
      toast.error("Failed to update profile");
    } finally {
      setIsLoading(false);
    }
  };

  if (!user) return null;

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Profile</h1>
        <p className="text-sm text-gray-500 mt-1">
          Manage your account information
        </p>
      </div>

      {/* Avatar card */}
      <Card>
        <CardHeader>
          <CardTitle>Profile Picture</CardTitle>
        </CardHeader>
        <div className="flex items-center gap-4">
          <Avatar name={user.full_name} src={user.avatar_url} size="xl" />
          <div>
            <p className="text-sm font-medium text-gray-900">{user.full_name}</p>
            <p className="text-xs text-gray-500 capitalize">{user.role}</p>
            <p className="text-xs text-gray-400 mt-1">{user.email}</p>
          </div>
        </div>
      </Card>

      {/* Profile form */}
      <Card>
        <CardHeader>
          <CardTitle>Personal Information</CardTitle>
        </CardHeader>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input
            label="Full name"
            error={errors.full_name?.message}
            required
            {...register("full_name")}
          />
          <Input
            label="Phone"
            type="tel"
            placeholder="+8801XXXXXXXXX"
            error={errors.phone?.message}
            {...register("phone")}
          />
          <div>
            <label className="label">Bio</label>
            <textarea
              className="input-field resize-none"
              rows={3}
              placeholder="Tell us about yourself..."
              {...register("bio")}
            />
            {errors.bio && (
              <p className="mt-1 text-xs text-red-600">{errors.bio.message}</p>
            )}
          </div>
          <Input
            label="Address"
            placeholder="Your address"
            {...register("address")}
          />
          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Division"
              placeholder="e.g. Dhaka"
              {...register("division")}
            />
            <Input
              label="District"
              placeholder="e.g. Mirpur"
              {...register("district")}
            />
          </div>
          <div className="flex justify-end pt-2">
            <Button type="submit" isLoading={isLoading}>
              Save changes
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
