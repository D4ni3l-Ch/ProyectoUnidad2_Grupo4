<template>
  <header class="barra">
    <strong>Gestión Inmobiliaria</strong>
    <span>Grupo 4</span>
  </header>
  <main class="contenido">
    <RouterView />
  </main>
</template>

<style>
body { margin: 0; font-family: system-ui, sans-serif; background: #f6f7f9; color: #1f1f1f; }
.barra { display: flex; justify-content: space-between; padding: 12px 24px; background: #1f3a5f; color: #fff; }
.contenido { max-width: 960px; margin: 32px auto; padding: 0 24px; }
</style>
