import { Suspense } from "react";

import { Spinner } from "@/components/ui";

import ResultsScreen from "./ResultsScreen";

/** SCR-04 추천 결과 */
export default function Page({ params }: PageProps<"/analyses/[id]/results">) {
  return (
    <Suspense fallback={<Spinner label="불러오는 중이에요" />}>
      <ResultsScreen params={params} />
    </Suspense>
  );
}
