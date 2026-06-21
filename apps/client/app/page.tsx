async function getApiStatus() {
  try {
    // Server-side fetch: runs inside the Next.js container, hits FastAPI
    // over the docker-compose internal network (service name "server").
    const res = await fetch(`${process.env.INTERNAL_API_URL}/health`, {
      cache: "no-store",
    });
    return res.ok ? "connected" : "unreachable";
  } catch {
    return "unreachable";
  }
}

export default async function Home() {
  const apiStatus = await getApiStatus();

  return (
    <main style={{ padding: "3rem", fontFamily: "sans-serif" }}>
      <h1>FastAPI + Next.js Starter</h1>
      <p>Client is running. API status: {apiStatus}</p>
      <p>
        <a href="/login">Log in</a> · <a href="/signup">Sign up</a>{" "}
        <a href="/platform-admin/login">Platform Admin Login</a>
      </p>
    </main>
  );
}
