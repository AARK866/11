<script setup lang="ts">import { useRoute } from 'vue-router'; const route=useRoute()</script>
<template>
<div class="shell">
  <aside class="sidebar">
    <div class="brand"><div class="brand-mark">AI</div><div><b>经营分析 Agent</b><small>Enterprise Console</small></div></div>
    <el-menu router :default-active="route.path" class="menu">
      <el-menu-item index="/">运行总览</el-menu-item>
      <el-menu-item index="/agent">Agent Lab</el-menu-item>
      <el-menu-item index="/metrics">指标语义层</el-menu-item>
      <el-menu-item index="/traces">Trace Explorer</el-menu-item>
      <el-menu-item index="/eval">Evaluation</el-menu-item>
      <el-menu-item index="/bad-cases">Bad Case</el-menu-item>
    </el-menu>
  </aside>
  <main class="main"><RouterView /></main>
</div>
</template>
