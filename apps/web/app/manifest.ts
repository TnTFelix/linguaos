import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "LinguaOS — Học tiếng Anh đa thế hệ",
    short_name: "LinguaOS",
    description: "Loa AI để bàn & Web App học tiếng Anh theo chuẩn Four Strands + FSRS",
    start_url: "/",
    display: "standalone",
    background_color: "#F5F5F7",
    theme_color: "#0071E3",
  };
}
