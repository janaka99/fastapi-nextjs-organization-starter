import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Use Webpack polling for file-change detection.
  //
  // WHY: Turbopack (the Next.js 16 default) uses OS-level inotify events for
  // file watching. When source code lives on a Windows NTFS drive and is
  // mounted into a Linux container via Docker Desktop's 9p bridge, inotify
  // events are NEVER delivered — so Turbopack never detects changes.
  //
  // Webpack's watchOptions.poll bypasses inotify entirely by periodically
  // stat()-ing files, which works correctly across the 9p mount.
  //
  // The dev command in docker-compose.override.yml is set to `next dev --webpack`
  // to opt out of Turbopack.
  webpack: (config, { dev }) => {
    if (dev) {
      config.watchOptions = {
        poll: 500,          // check for changes every 500ms
        aggregateTimeout: 300, // wait 300ms after a change before rebuilding
      };
    }
    return config;
  },
};

export default nextConfig;

