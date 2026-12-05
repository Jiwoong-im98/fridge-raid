import { Suspense } from "react";

import { Spinner } from "@/components/ui";

import RecipeScreen from "./RecipeScreen";

/** SCR-05 레시피 상세 */
export default function Page({ params }: PageProps<"/analyses/[id]/recipes/[recipeId]">) {
  return (
    <Suspense fallback={<Spinner label="불러오는 중이에요" />}>
      <RecipeScreen params={params} />
    </Suspense>
  );
}
