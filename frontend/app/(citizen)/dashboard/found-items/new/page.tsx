"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import toast from "react-hot-toast";
import { foundItemsApi } from "@/lib/api/found-items";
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
  "black","white","red","blue","green","yellow",
  "orange","purple","pink","brown","gray",
  "silver","gold","multicolor","other",
] as const;

const schema = z.object({
  title:                  z.string().min(3, "Title must be at least 3 characters"),
  description:            z.string().min(10, "Description must be at least 10 characters"),
  category:               z.enum(CATEGORIES, { required_error: "Category is required" }),
  color:                  z.string().optional(),
  brand:                  z.string().optional(),
  found_date:             z.string().min(1, "Found date is required"),
  found_location:         z.string().min(3, "Location description is required"),
  found_division:         z.string().optional(),
  found_district:         z.string().optional(),
  latitude:               z.coerce.number().optional(),
  longitude:              z.coerce.number().optional(),
  storage_location:       z.string().optional(),
  is_handed_to_authority: z.boolean().default(false),
});


type FormData = z.infer<typeof schema>;

export default function ReportFoundItemPage() {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      is_handed_to_authority: false,
      latitude: 23.8103,
      longitude: 90.4125,
    },
  });

const onSubmit = async (data: FormData) => {
  setIsLoading(true);
  try {
    await foundItemsApi.create({
      title:                  data.title,
      description:            data.description,
      category:               data.category,
      color:                  data.color,
      brand:                  data.brand,
      found_date:             data.found_date,
      found_location:         data.found_location,
      found_division:         data.found_division,
      found_district:         data.found_district,
      latitude:               data.latitude,
      longitude:              data.longitude,
      storage_location:       data.storage_location,
      is_handed_to_authority: data.is_handed_to_authority,
    });
    toast.success("Found item reported successfully!");
    router.push("/dashboard/found-items");
  } catch (err: unknown) {
    const error = err as { response?: { data?: { detail?: string } } };
    toast.error(error?.response?.data?.detail || "Failed to report found item");
  } finally {
    setIsLoading(false);
  }
};


  return (
    <div className="max-w-2xl space-y-6">
      <div className="flex items-center gap-3">
        <Link
          href="/dashboard/found-items"
          className="p-2 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors"
        >
          <ArrowLeft size={18} />
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Report Found Item</h1>
          <p className="text-sm text-gray-500 mt-0.5">
            Help reunite this item with its owner
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Basic Info */}
        <Card>
          <CardHeader>
            <CardTitle>Item Information</CardTitle>
          </CardHeader>
          <div className="space-y-4">
            <Input
              label="Item title"
              placeholder="e.g. Blue leather wallet"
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
                placeholder="Describe the item — color, brand, contents, condition, any identifying marks..."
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
                      {c.charAt(0).toUpperCase() + c.slice(1)}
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
            <Input
              label="Brand"
              placeholder="e.g. Nike, Samsung"
              {...register("brand")}
            />
          </div>
        </Card>

        {/* Found Details */}
      <Card>
  <CardHeader>
    <CardTitle>Where & When Found</CardTitle>
  </CardHeader>
  <div className="space-y-4">
    <Input
      label="Date found"
      type="date"
      error={errors.found_date?.message}
      required
      {...register("found_date")}
    />
    <Input
      label="Location description"
      placeholder="e.g. Gulshan-2 near the park entrance"
      error={errors.found_location?.message}
      hint="Describe where you found it as clearly as possible"
      required
      {...register("found_location")}
    />
    <div className="grid grid-cols-2 gap-4">
      <Input
        label="Division"
        placeholder="e.g. Dhaka"
        {...register("found_division")}
      />
      <Input
        label="District"
        placeholder="e.g. Gulshan"
        {...register("found_district")}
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


        {/* Storage */}
        <Card>
          <CardHeader>
            <CardTitle>Storage & Handover</CardTitle>
          </CardHeader>
          <div className="space-y-4">
            <Input
              label="Storage location"
              placeholder="Where is the item currently kept?"
              {...register("storage_location")}
            />
            <label className="flex items-center gap-3 cursor-pointer">
              <input
                type="checkbox"
                className="w-4 h-4 text-primary-600 rounded"
                {...register("is_handed_to_authority")}
              />
              <div>
                <p className="text-sm font-medium text-gray-900">
                  Handed to authority
                </p>
                <p className="text-xs text-gray-500">
                  Check if you&apos;ve submitted this to police or lost & found office
                </p>
              </div>
            </label>
          </div>
        </Card>

        <div className="flex gap-3 justify-end">
          <Link href="/dashboard/found-items">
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