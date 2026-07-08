<template>
  <div class="page-container">
    <el-card class="page-card">
      <template #header>
        <div class="card-header">
          <span>插件列表（{{ items.length }} 个）</span>
          <div class="header-controls">
            <el-checkbox v-model="showHidden" @change="loadData">显示隐藏插件</el-checkbox>
            <el-button size="small" @click="loadData">刷新</el-button>
            <el-popconfirm title="确定重载所有插件？" @confirm="onReload">
              <template #reference>
                <el-button type="primary" size="small">重载插件</el-button>
              </template>
            </el-popconfirm>
          </div>
        </div>
      </template>

      <el-row :gutter="16">
        <!-- 分类树 -->
        <el-col :xs="24" :md="6">
          <div class="tree-box">
            <div class="tree-title">分类</div>
            <el-tree
              :data="treeData"
              :props="treeProps"
              node-key="label"
              default-expand-all
              @node-click="onNodeClick"
            />
          </div>
        </el-col>

        <!-- 插件表格 -->
        <el-col :xs="24" :md="18">
          <el-table :data="filteredItems" v-loading="loading" size="small" stripe>
            <el-table-column label="显示名" min-width="120">
              <template #default="{ row }">{{ row.display_name }}</template>
            </el-table-column>
            <el-table-column label="命令" min-width="160">
              <template #default="{ row }">
                <el-tag v-for="cmd in row.commands" :key="cmd" size="small" style="margin-right: 4px">/{{ cmd }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="描述" prop="description" min-width="180" show-overflow-tooltip />
            <el-table-column label="分类" prop="category" width="120" />
            <el-table-column label="类型" width="80" align="center">
              <template #default="{ row }">
                <el-tag :type="row.is_builtin ? 'success' : 'warning'" size="small">
                  {{ row.is_builtin ? '内置' : '自定义' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="隐藏" width="70" align="center">
              <template #default="{ row }">
                <el-tag v-if="row.hidden" type="info" size="small">是</el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
          </el-table>
          <div v-if="!filteredItems.length" class="empty-tip">暂无插件</div>
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getPlugins, reloadPlugins } from '../api/plugins'

const items = ref([])
const treeData = ref([])
const showHidden = ref(false)
const loading = ref(false)
const selectedCategory = ref('')

const treeProps = { label: 'label', children: 'children' }

const filteredItems = computed(() => {
  if (!selectedCategory.value) return items.value
  return items.value.filter((p) => p.category === selectedCategory.value)
})

// 把后端的 category_tree 转成 el-tree 需要的 {label, children} 结构
function buildTree(tree) {
  const result = []
  for (const [name, node] of Object.entries(tree || {})) {
    const nodeData = { label: name, category: name }
    const childArr = buildTree(node.children)
    if (node.plugins?.length || childArr.length) {
      nodeData.children = [
        ...node.plugins.map((p) => ({ label: p.display_name, isLeaf: true })),
        ...childArr
      ]
    }
    result.push(nodeData)
  }
  return result
}

function onNodeClick(data) {
  // 只在点击分类节点（有 category 字段）时过滤
  if (data.category !== undefined) {
    selectedCategory.value = data.category
  } else {
    selectedCategory.value = ''
  }
}

async function loadData() {
  loading.value = true
  try {
    const data = await getPlugins(showHidden.value)
    items.value = data.items || []
    treeData.value = buildTree(data.category_tree)
  } finally {
    loading.value = false
  }
}

async function onReload() {
  const data = await reloadPlugins()
  ElMessage.success(`已重载 ${data.count} 个插件`)
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.header-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}
.tree-box {
  border: 1px solid #ebeef5;
  border-radius: 4px;
  padding: 8px;
  min-height: 300px;
}
.tree-title {
  font-size: 13px;
  color: #909399;
  margin-bottom: 8px;
  padding-bottom: 8px;
  border-bottom: 1px solid #ebeef5;
}
</style>
