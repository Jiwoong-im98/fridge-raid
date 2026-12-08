import { Suspense } from "react";

import RecipeScreen from "@/app/analyses/[id]/recipes/[recipeId]/RecipeScreen";
import { Spinner } from "@/components/ui";

/** SCR-05 레시피 상세 — SCR-08 둘러보기에서 연 경우 (분석 없음, 보유 표시 없음) */
export default function Page({ params }: PageProps<"/recipes/[recipeId]">) {
  return (
    <Suspense fallback={<Spinner label="불러오는 중이에요" />}>
      <RecipeScreen params={params} />
    </Suspense>
  );
}
