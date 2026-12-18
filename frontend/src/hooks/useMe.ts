import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/services/api";
import type { Me } from "@/lib/types";

export function useMe(enabled = true) {
  return useQuery({
    queryKey: ["me"],
    queryFn: () => apiGet<Me>("/me"),
    enabled,
    staleTime: 10_000,
    retry: 1,
  });
}
