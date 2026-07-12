"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import toast from "react-hot-toast";
import { lostItemsApi } from "@/lib/api/lost-items";
import Card, { CardHeader, CardTitle } from "@/components/ui/Card";
import Button from "@/components/ui/Button";
import Input from "@/components/ui/Input";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";

const CATEGORIES = [
  "electronics", "documents", "wallet_money", "jewelry",
  "clothing", "bags", "keys", "mobile_phone",
  "vehicle", "pet", "medical", "other",
] as const;

const COLORS = [
  "black", "white", "red", "blue", "green", "yellow",
  "orange", "purple", "pink", "brown", "gray",
  "silver", "gold", "multicolor", "other",
] as const;

const schema = z.object({
  title:                z.string().min(3, "Title must be at least 3 characters"),
  description:          z.string().min(10, "Description must be at least 10 characters"),
  category:             z.enum(CATEGORIES, { required_error: "Category is required" }),
  subcategory:          z.string().optional(),
  brand:                z.string().optional(),
  model:                z.string().optional(),
  color:                z.string().optional(),
  size:                 z.string().optional(),
  serial_number:        z.string().optional(),
  distinctive_features: z.string().optional(),
  lost_date:            z.string().min(1, "Lost date is required"),
  lost_location:        z.string().min(3, "Location description is required"),
  lost_division:        z.string().optional(),
  lost_district:        z.string().optional(),
  latitude:             z.coerce.number().optional(),
  longitude:            z.coerce.number().optional(),
  reward_offered:       z.boolean().default(false),
  reward_amount:        z.coerce.number().min(0).optional(),
});

type FormData = z.infer<typeof schema>;

export default function ReportLostItemPage() {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      reward_offered: false,
      latitude: 23.8103,
      longitude: 90.4125,
    },
  });

  const rewardOffered = watch("reward_offered");

  const onSubmit = async (data: FormData) => {
    setIsLoading(true);
    try {
      await lostItemsApi.create({
        title:                data.title,
        description:          data.description,
        category:             data.category,
        subcategory:          data.subcategory,
        brand:                data.brand,
        model:                data.model,
        color:                data.color,
        size:                 data.size,
        serial_number:        data.serial_number,
        distinctive_features: data.distinctive_features,
        lost_date:            data.lost_date,
        lost_location:        data.lost_location,
        lost_division:        data.lost_division,
        lost_district:        data.lost_district,
        latitude:             data.latitude,
        longitude:            data.longitude,
        reward_offered:       data.reward_offered,
        reward_amount:        data.reward_amount,
      });
      toast.success("Lost item reported successfully!");
      router.push("/dashboard/lost-items");
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } };
      toast.error(error?.response?.data?.detail || "Failed to report lost item");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Link
          href="/dashboard/lost-items"
          className="p-2 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors"
        >
          <ArrowLeft size={18} />
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Report Lost Item</h1>
          <p className="text-sm text-gray-500 mt-0.5">
            Provide as much detail as possible to help our AI find matches
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Basic Info */}
        <Card>
          <CardHeader>
            <CardTitle>Basic Information</CardTitle>
          </CardHeader>
          <div className="space-y-4">
            <Input
              label="Item title"
              placeholder="e.g. Black iPhone 14 Pro"
              error={errors.title?.message}
              required
              {...register("title")}
            />
            <div>
              <label className="label">
                Description <span className="text-red-500">*</span>
              </label>
              <textarea
                className="input-field resize-none"
                rows={4}
                placeholder="Describe the item in detail — color, size, distinguishing marks, contents, etc."
                {...register("description")}
              />
              {errors.description && (
                <p className="mt-1 text-xs text-red-600">
                  {errors.description.message}
                </p>
              )}
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">
                  Category <span className="text-red-500">*</span>
                </label>
                <select className="input-field" {...register("category")}>
                  <option value="">Select category</option>
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>
                      {c.replace(/_/g, " ").replace(/\b\w/g, (l) => l.toUpperCase())}
                    </option>
                  ))}
                </select>
                {errors.category && (
                  <p className="mt-1 text-xs text-red-600">
                    {errors.category.message}
                  </p>
                )}
              </div>
              <div>
                <label className="label">Color</label>
                <select className="input-field" {...register("color")}>
                  <option value="">Select color</option>
                  {COLORS.map((c) => (
                    <option key={c} value={c}>
                      {c.charAt(0).toUpperCase() + c.slice(1)}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <Input
                label="Brand"
                placeholder="e.g. Apple, Samsung"
                {...register("brand")}
              />
              <Input
                label="Model"
                placeholder="e.g. iPhone 14 Pro"
                {...register("model")}
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <Input
                label="Size"
                placeholder="e.g. Medium, 42"
                {...register("size")}
              />
              <Input
                label="Serial number"
                placeholder="If applicable"
                {...register("serial_number")}
              />
            </div>

            <div>
              <label className="label">Distinctive features</label>
              <textarea
                className="input-field resize-none"
                rows={2}
                placeholder="Any scratches, stickers, engravings, or unique marks..."
                {...register("distinctive_features")}
              />
            </div>
          </div>
        </Card>

        {/* Loss Details */}
        <Card>
          <CardHeader>
            <CardTitle>Where & When Lost</CardTitle>
          </CardHeader>
          <div className="space-y-4">
            <Input
              label="Date lost"
              type="date"
              error={errors.lost_date?.message}
              required
              {...register("lost_date")}
            />
            <Input
              label="Location description"
              placeholder="e.g. Mirpur-10 bus stop, near the main gate"
              error={errors.lost_location?.message}
              hint="Describe where you lost it as clearly as possible"
              required
              {...register("lost_location")}
            />
            <div className="grid grid-cols-2 gap-4">
              <Input
                label="Division"
                placeholder="e.g. Dhaka"
                {...register("lost_division")}
              />
              <Input
                label="District"
                placeholder="e.g. Mirpur"
                {...register("lost_district")}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <Input
                label="Latitude (optional)"
                type="number"
                step="any"
                placeholder="23.8103"
                {...register("latitude")}
              />
              <Input
                label="Longitude (optional)"
                type="number"
                step="any"
                placeholder="90.4125"
                {...register("longitude")}
              />
            </div>
          </div>
        </Card>

        {/* Reward */}
        <Card>
          <CardHeader>
            <CardTitle>Reward</CardTitle>
          </CardHeader>
          <div className="space-y-4">
            <label className="flex items-center gap-3 cursor-pointer">
              <input
                type="checkbox"
                className="w-4 h-4 text-primary-600 rounded"
                {...register("reward_offered")}
              />
              <div>
                <p className="text-sm font-medium text-gray-900">
                  Offer a reward
                </p>
                <p className="text-xs text-gray-500">
                  Offering a reward increases response rate
                </p>
              </div>
            </label>
            {rewardOffered && (
              <Input
                label="Reward amount (BDT)"
                type="number"
                placeholder="500"
                {...register("reward_amount")}
              />
            )}
          </div>
        </Card>

        {/* Submit */}
        <div className="flex gap-3 justify-end">
          <Link href="/dashboard/lost-items">
            <Button variant="secondary">Cancel</Button>
          </Link>
          <Button type="submit" isLoading={isLoading}>
            Submit Report
          </Button>
        </div>
      </form>
    </div>
  );
}
