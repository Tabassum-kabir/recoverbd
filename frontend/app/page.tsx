import Link from "next/link";
import { Search, Shield, Zap, MapPin, Bell, Users } from "lucide-react";

const features = [
  {
    icon: Zap,
    title: "AI-Powered Matching",
    description:
      "Sentence-BERT and FAISS vector search automatically match lost items with found reports in seconds.",
    color: "bg-yellow-50 text-yellow-600",
  },
  {
    icon: Search,
    title: "Smart OCR Extraction",
    description:
      "EasyOCR extracts text from document images to identify items even from photos.",
    color: "bg-blue-50 text-blue-600",
  },
  {
    icon: MapPin,
    title: "Location Intelligence",
    description:
      "Geographic proximity scoring ensures matches are relevant to where items were lost and found.",
    color: "bg-green-50 text-green-600",
  },
  {
    icon: Shield,
    title: "Verified Claims",
    description:
      "Multi-step claim verification with proof submission ensures items reach their rightful owners.",
    color: "bg-purple-50 text-purple-600",
  },
  {
    icon: Bell,
    title: "Instant Notifications",
    description:
      "Get notified immediately when a match is found for your lost item via email or in-app alerts.",
    color: "bg-red-50 text-red-600",
  },
  {
    icon: Users,
    title: "Organization Support",
    description:
      "Airports, hospitals, and transit authorities can manage large found-item inventories.",
    color: "bg-teal-50 text-teal-600",
  },
];

const stats = [
  { value: "10,000+", label: "Items Reported" },
  { value: "87%",     label: "Match Accuracy" },
  { value: "3,500+",  label: "Items Recovered" },
  { value: "64",      label: "Districts Covered" },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white">
      {/* Navbar */}
      <header className="sticky top-0 z-40 bg-white/80 backdrop-blur border-b border-gray-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary-600 flex items-center justify-center">
              <span className="text-white text-sm font-bold">R</span>
            </div>
            <span className="font-bold text-gray-900 text-lg">
              Recover<span className="text-primary-600">BD</span>
            </span>
          </div>
          <nav className="hidden md:flex items-center gap-6">
            <Link href="#features" className="text-sm text-gray-600 hover:text-gray-900">
              Features
            </Link>
            <Link href="#how-it-works" className="text-sm text-gray-600 hover:text-gray-900">
              How it works
            </Link>
            <Link href="/login" className="text-sm text-gray-600 hover:text-gray-900">
              Sign in
            </Link>
            <Link
              href="/register"
              className="btn-primary text-sm px-4 py-2"
            >
              Get Started Free
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero */}
      <section className="relative bg-gradient-to-br from-primary-50 via-white to-blue-50 pt-20 pb-28 px-4">
        <div className="max-w-4xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 bg-primary-50 border border-primary-100 text-primary-700 text-xs font-medium px-3 py-1.5 rounded-full mb-6">
            <Zap size={12} />
            Powered by Sentence-BERT + FAISS AI Engine
          </div>
          <h1 className="text-5xl md:text-6xl font-bold text-gray-900 mb-6 leading-tight">
            Bangladesh&apos;s Smartest
            <span className="text-primary-600 block">Lost & Found Platform</span>
          </h1>
          <p className="text-xl text-gray-600 mb-10 max-w-2xl mx-auto leading-relaxed">
            Report lost items, get AI-powered matches instantly, and recover
            what matters most — all in one intelligent platform built for Bangladesh.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link href="/register" className="btn-primary text-base px-8 py-3">
              Report a Lost Item
            </Link>
            <Link href="/register" className="btn-secondary text-base px-8 py-3">
              I Found Something
            </Link>
          </div>
        </div>
      </section>

      {/* Stats */}
      <section className="bg-primary-600 py-12">
        <div className="max-w-5xl mx-auto px-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center">
            {stats.map((stat) => (
              <div key={stat.label}>
                <p className="text-3xl font-bold text-white">{stat.value}</p>
                <p className="text-primary-200 text-sm mt-1">{stat.label}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-20 px-4 bg-gray-50">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-14">
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              Why RecoverBD?
            </h2>
            <p className="text-gray-500 max-w-xl mx-auto">
              Built with cutting-edge AI to maximize your chances of recovering
              lost items across Bangladesh.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((feature) => {
              const Icon = feature.icon;
              return (
                <div
                  key={feature.title}
                  className="bg-white rounded-xl p-6 shadow-card border border-gray-100 hover:shadow-card-hover transition-shadow"
                >
                  <div className={`w-12 h-12 rounded-xl flex items-center justify-center mb-4 ${feature.color}`}>
                    <Icon size={22} />
                  </div>
                  <h3 className="font-semibold text-gray-900 mb-2">
                    {feature.title}
                  </h3>
                  <p className="text-sm text-gray-500 leading-relaxed">
                    {feature.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="py-20 px-4 bg-white">
        <div className="max-w-4xl mx-auto">
          <div className="text-center mb-14">
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              How It Works
            </h2>
            <p className="text-gray-500">Three simple steps to recover your item</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                step: "01",
                title: "Report Your Item",
                desc: "Submit details about your lost item — description, photos, location, and date.",
              },
              {
                step: "02",
                title: "AI Finds Matches",
                desc: "Our AI engine scans all found items and ranks matches by confidence score.",
              },
              {
                step: "03",
                title: "Claim & Recover",
                desc: "Submit a claim with proof, get verified, and arrange pickup with the finder.",
              },
            ].map((step) => (
              <div key={step.step} className="text-center">
                <div className="w-14 h-14 rounded-2xl bg-primary-600 text-white text-xl font-bold flex items-center justify-center mx-auto mb-4">
                  {step.step}
                </div>
                <h3 className="font-semibold text-gray-900 mb-2">{step.title}</h3>
                <p className="text-sm text-gray-500 leading-relaxed">{step.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="bg-primary-600 py-16 px-4">
        <div className="max-w-2xl mx-auto text-center">
          <h2 className="text-3xl font-bold text-white mb-4">
            Lost something? Let AI find it.
          </h2>
          <p className="text-primary-200 mb-8">
            Join thousands of Bangladeshis who have recovered their lost items
            using RecoverBD.
          </p>
          <Link
            href="/register"
            className="inline-flex items-center justify-center px-8 py-3 bg-white text-primary-600 font-semibold rounded-lg hover:bg-primary-50 transition-colors"
          >
            Get Started Free
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-900 text-gray-400 py-10 px-4">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded bg-primary-600 flex items-center justify-center">
              <span className="text-white text-xs font-bold">R</span>
            </div>
            <span className="text-sm font-semibold text-white">
              Recover<span className="text-primary-400">BD</span>
            </span>
          </div>
          <p className="text-xs">
            © {new Date().getFullYear()} RecoverBD. Built for Bangladesh.
          </p>
          <div className="flex gap-4 text-xs">
            <Link href="/login" className="hover:text-white transition-colors">
              Sign In
            </Link>
            <Link href="/register" className="hover:text-white transition-colors">
              Register
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
