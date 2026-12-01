<script setup lang="ts">
import AppToaster from './components/AppToaster.vue'
import ConfirmDialog from './components/ConfirmDialog.vue'
import SessionExpiredModal from './components/SessionExpiredModal.vue'
</script>

<template>
  <RouterView />
  <SessionExpiredModal />
  <ConfirmDialog />
  <AppToaster />
</template>
