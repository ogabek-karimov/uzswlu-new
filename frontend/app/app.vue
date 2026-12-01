<script setup lang="ts">
// canonical, hreflang, Open Graph va Twitter umumiy teglari — app/composables/useSeo.ts
useSiteSeo()
</script>

<template>
  <NuxtRouteAnnouncer />
  <!-- Sahifalar orasida o'tish 200 ms dan uzoq cho'zilsa (ma'lumot kutilmoqda) — tepada ingichka chiziq: bosilgan havola
       «ishlamayapti/qotib qoldi» deb o'ylanmasin. Tez o'tishlarda (keshdan) ko'rinmaydi — throttle. -->
  <NuxtLoadingIndicator color="linear-gradient(90deg,#5b4bbe,#00fcb4)" :height="3" :throttle="200" />
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>
