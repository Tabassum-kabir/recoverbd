import Navbar from "./Navbar";

export default function PublicLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen flex flex-col bg-gray-50">
      <Navbar />
      <main className="flex-1">{children}</main>
      <footer className="bg-white border-t border-gray-100 py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <div className="w-6 h-6 rounded bg-primary-600 flex items-center justify-center">
                <span className="text-white text-xs font-bold">R</span>
              </div>
              <span className="text-sm font-semibold text-gray-900">
                Recover<span className="text-primary-600">BD</span>
              </span>
            </div>
            <p className="text-xs text-gray-400">
              © {new Date().getFullYear()} RecoverBD. AI-Powered Lost & Found Platform for Bangladesh.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
