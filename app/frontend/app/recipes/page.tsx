import { Suspense } from "react";

import { Spinner } from "@/components/ui";

import RecipesScreen from "./RecipesScreen";

/** SCR-08 레시피 둘러보기 (08) */
export default function Page() {
  return (
    <Suspense fallback={<Spinner label="불러오는 중이에요" />}>
      <RecipesScreen />
    </Suspense>
  );
}
