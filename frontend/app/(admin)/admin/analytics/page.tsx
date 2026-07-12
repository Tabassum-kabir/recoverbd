"use client";

import { useQuery } from "@tanstack/react-query";
import apiClient from "@/lib/api/client";
import Card, { CardHeader, CardTitle } from "@/components/ui/Card";
import Spinner from "@/components/ui/Spinner";
import type { AnalyticsSummary } from "@/lib/types";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, PieChart, Pie,
  Cell, Legend,
} from "recharts";

const COLORS = ["#3b82f6", "#22c55e", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4"];

export default function AdminAnalyticsPage() {
  const { data: summary, isLoading } = useQuery({
    queryKey: ["analytics-summary"],
    queryFn: async () => {
      const res = await apiClient.get<AnalyticsSummary>("/analytics/summary");
      return res.data;
    },
  });

  const { data: categories } = useQuery({
    queryKey: ["analytics-categories"],
    queryFn: async () => {
      const res = await apiClient.get<{ category: string; count: number }[]>(
        "/analytics/categories"
      );
      return res.data;
    },
  });

  const { data: trends } = useQuery({
    queryKey: ["analytics-trends"],
    queryFn: async () => {
      const res = await apiClient.get<
        { date: string; lost: number; found: number; matches: number }[]
      >("/analytics/trends");
      return res.data;
    },
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Spinner size="lg" text="Loading analytics..." />
      </div>
    );
  }

  const summaryCards = [
    { label: "Recovery Rate",  value: `${((summary?.recovery_rate ?? 0) * 100).toFixed(1)}%` },
    { label: "Total Lost",     value: summary?.total_lost_items ?? 0 },
    { label: "Total Found",    value: summary?.total_found_items ?? 0 },
    { label: "Total Matches",  value: summary?.total_matches ?? 0 },
    { label: "Total Claims",   value: summary?.total_claims ?? 0 },
    { label: "Active Users",   value: summary?.active_users ?? 0 },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
        <p className="text-sm text-gray-500 mt-1">Platform performance overview</p>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
        {summaryCards.map((card) => (
          <Card key={card.label} className="text-center">
            <p className="text-3xl font-bold text-primary-600">{card.value}</p>
            <p className="text-sm text-gray-500 mt-1">{card.label}</p>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Trends chart */}
        {trends && trends.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle>Item Trends</CardTitle>
            </CardHeader>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="lost"    fill="#ef4444" name="Lost"    radius={[4,4,0,0]} />
                <Bar dataKey="found"   fill="#22c55e" name="Found"   radius={[4,4,0,0]} />
                <Bar dataKey="matches" fill="#3b82f6" name="Matches" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        )}

        {/* Categories pie chart */}
        {categories && categories.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle>Items by Category</CardTitle>
            </CardHeader>
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={categories}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  outerRadius={90}
                  label={({ category, percent }) =>
                    `${category} ${(percent * 100).toFixed(0)}%`
                  }
                  labelLine={false}
                >
                  {categories.map((_, index) => (
                    <Cell
                      key={`cell-${index}`}
                      fill={COLORS[index % COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </Card>
        )}
      </div>
    </div>
  );
}
