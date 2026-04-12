/** @type {import("next").NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  webpack(config, { dev }) {
    if (dev && process.env.EKG_FRONTEND_SUBST === "1") {
      config.cache = false;
    }

    return config;
  }
};

export default nextConfig;
