/**
 * 냉장고 레시피 로고 "냉장고 카메라" (08): 세운 냉장고 몸체가 카메라다.
 * 꼭대기 셔터 버튼, 위 칸(냉동)에 플래시·뷰파인더, 아래 칸에 큰 렌즈와 냉장고 손잡이.
 * app/icon.svg 와 같은 그림
 */
export default function Logo({ size = 96, className = "" }: { size?: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 96 96" role="img" aria-label="냉장고 레시피 로고" className={className}>
      <rect width="96" height="96" rx="24" fill="#f97316" />
      <rect x="53" y="9" width="11" height="7" rx="2.5" fill="#fff" />
      <rect x="25" y="14" width="46" height="70" rx="10" fill="#fff" />
      <rect x="25" y="33" width="46" height="3" fill="#fdba74" />
      <rect x="47" y="20" width="16" height="8" rx="2.5" fill="#1c1917" />
      <circle cx="35" cy="24" r="3.5" fill="#f97316" />
      <rect x="29" y="43" width="3.5" height="14" rx="1.75" fill="#f97316" />
      <circle cx="51" cy="60" r="15" fill="#1c1917" />
      <circle cx="51" cy="60" r="10" fill="#f97316" />
      <circle cx="51" cy="60" r="5.5" fill="#1c1917" />
      <circle cx="55" cy="56" r="2.2" fill="#fff" />
    </svg>
  );
}
