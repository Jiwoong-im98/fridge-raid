import { Suspense } from "react";

import { Spinner } from "@/components/ui";

import ConfirmScreen from "./ConfirmScreen";

/** SCR-03 재료 확인·수정. id 는 요청 때 정해지므로 Suspense 로 감싼다 (cacheComponents) */
export default function Page({ params }: PageProps<"/analyses/[id]">) {
  return (
    <Suspense fallback={<Spinner label="불러오는 중이에요" />}>
      <ConfirmScreen params={params} />
    </Suspense>
  );
}
