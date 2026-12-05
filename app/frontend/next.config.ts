import { networkInterfaces } from "node:os";

import type { NextConfig } from "next";

/** 같은 와이파이의 휴대폰에서 개발 서버에 접속할 수 있게 이 PC 의 IPv4 주소를 허용한다 (개발 모드에만 적용) */
const lanHosts = Object.values(networkInterfaces())
  .flat()
  .filter((n) => n && n.family === "IPv4" && !n.internal)
  .map((n) => n!.address);

const nextConfig: NextConfig = {
  /* config options here */
  allowedDevOrigins: lanHosts,
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
