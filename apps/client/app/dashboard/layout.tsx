function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div>
      <header className="flex justify-between py-4  text-white">
        <div>
          <h1 className="text-lg font-bold">Dashboard</h1>
        </div>
        <div className="flex gap-4">
          <button className="text-white bg-red-600 px-4 py-2 rounded-xl">
            Sign Out
          </button>
        </div>
      </header>
      {children}
    </div>
  );
}

export default AuthLayout;
