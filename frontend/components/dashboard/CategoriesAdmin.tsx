"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { CookingPot, LayoutGrid, Pencil, Plus, Save, Trash2, X } from "lucide-react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/Loading";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { getErrorMessage } from "@/lib/api/errors";
import { categoriesApi } from "@/lib/api/manage";
import { EMPTY_CATEGORY as EMPTY, validateCategory, type CategoryDraft as Draft } from "@/lib/category-form";
import { mediaUrl } from "@/lib/media";
import type { CategoryDto } from "@/types";
import { usePublicCacheRefresh } from "./shared";

/** Quản lý danh mục (FR-CAT-003, 004, 005) dành cho quản trị viên. */
export function CategoriesAdmin() {
  const queryClient = useQueryClient();
  const refreshCache = usePublicCacheRefresh();
  const categories = useQuery({ queryKey: ["admin-categories"], queryFn: categoriesApi.list });
  const [editing, setEditing] = useState<CategoryDto | null>(null);
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [error, setError] = useState<string | null>(null);

  const done = (message: string) => {
    toast.success(message);
    void queryClient.invalidateQueries({ queryKey: ["admin-categories"] });
    refreshCache();
  };

  const save = useMutation({
    mutationFn: () => {
      const body = { name: draft.name.trim(), description: draft.description.trim() || null };
      return editing
        ? categoriesApi.update(editing.id, { ...body, imageUrl: draft.imageUrl.trim() || null, orderIndex: null })
        : categoriesApi.create(body);
    },
    onSuccess: (saved) => {
      done(editing ? `Đã cập nhật "${saved.name}"` : `Đã thêm "${saved.name}"`);
      reset();
    },
    onError: (e) => setError(getErrorMessage(e)),
  });

  function reset() {
    setEditing(null);
    setDraft(EMPTY);
    setError(null);
  }

  function startEdit(category: CategoryDto) {
    setEditing(category);
    setDraft({ name: category.name, description: category.description ?? "", imageUrl: category.imageUrl ?? "" });
    setError(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    const problem = validateCategory(draft);
    if (problem) return setError(problem);
    setError(null);
    save.mutate();
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[22rem_1fr]">
      <Card className="xl:sticky xl:top-24 xl:self-start">
        <CardHeader>
          <CardTitle>{editing ? "Sửa danh mục" : "Thêm danh mục"}</CardTitle>
          <CardDescription>
            {editing ? `Đường dẫn /categories/${editing.slug} giữ nguyên khi đổi tên.` : "Đường dẫn được tạo tự động từ tên (bỏ dấu)."}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={submit} noValidate className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="cat-name">Tên danh mục</Label>
              <Input id="cat-name" value={draft.name} maxLength={50} placeholder="Ví dụ: Món miền Trung"
                onChange={(e) => setDraft({ ...draft, name: e.target.value })} aria-invalid={error ? true : undefined} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="cat-desc">Mô tả</Label>
              <Textarea id="cat-desc" rows={3} value={draft.description} maxLength={2000}
                onChange={(e) => setDraft({ ...draft, description: e.target.value })} />
            </div>
            {editing && (
              <div className="space-y-1.5">
                <Label htmlFor="cat-image">Ảnh đại diện (đường dẫn)</Label>
                <Input id="cat-image" value={draft.imageUrl} placeholder="https://... hoặc /uploads/..."
                  onChange={(e) => setDraft({ ...draft, imageUrl: e.target.value })} />
              </div>
            )}
            {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
            <div className="flex gap-2">
              <Button type="submit" disabled={save.isPending}>
                {editing ? <Save /> : <Plus />} {editing ? "Lưu" : "Thêm"}
              </Button>
              {editing && (
                <Button type="button" variant="ghost" onClick={reset}>
                  <X /> Hủy
                </Button>
              )}
            </div>
          </form>
        </CardContent>
      </Card>

      <section aria-label="Danh sách danh mục">
        {categories.error ? (
          <ErrorState message={getErrorMessage(categories.error)} action={<Button onClick={() => categories.refetch()}>Thử lại</Button>} />
        ) : !categories.data ? (
          <LoadingState text="Đang tải danh mục..." />
        ) : categories.data.length === 0 ? (
          <EmptyState icon={LayoutGrid} title="Chưa có danh mục" description="Thêm danh mục đầu tiên ở khung bên trái." />
        ) : (
          <div className="overflow-hidden rounded-xl border bg-card">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-20">Ảnh</TableHead>
                  <TableHead>Danh mục</TableHead>
                  <TableHead className="hidden md:table-cell">Số công thức</TableHead>
                  <TableHead className="w-28"><span className="sr-only">Thao tác</span></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {categories.data.map((category) => (
                  <CategoryRow key={category.id} category={category} onEdit={() => startEdit(category)} onDeleted={done} />
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </section>
    </div>
  );
}

function CategoryRow({ category, onEdit, onDeleted }: { category: CategoryDto; onEdit: () => void; onDeleted: (message: string) => void }) {
  const image = mediaUrl(category.imageUrl);
  return (
    <TableRow data-testid="category-row">
      <TableCell>
        {image ? (
          // eslint-disable-next-line @next/next/no-img-element -- ảnh do backend phục vụ
          <img src={image} alt="" className="size-12 rounded-md object-cover" />
        ) : (
          <span className="flex size-12 items-center justify-center rounded-md bg-muted"><CookingPot className="size-5 text-muted-foreground" /></span>
        )}
      </TableCell>
      <TableCell>
        <p className="font-medium">{category.name}</p>
        <p className="text-xs text-muted-foreground">/categories/{category.slug}</p>
      </TableCell>
      <TableCell className="hidden md:table-cell">{category.recipeCount}</TableCell>
      <TableCell>
        <div className="flex justify-end gap-1">
          <Button variant="ghost" size="icon" aria-label={`Sửa ${category.name}`} onClick={onEdit}>
            <Pencil />
          </Button>
          <ConfirmDialog
            trigger={
              <Button variant="ghost" size="icon" aria-label={`Xóa ${category.name}`} className="text-destructive">
                <Trash2 />
              </Button>
            }
            title={`Xóa danh mục "${category.name}"?`}
            description="Chỉ xóa được danh mục không còn công thức nào (kể cả bài trong mục Đã xóa)."
            confirmText="Xóa"
            destructive
            onConfirm={async () => {
              try {
                await categoriesApi.remove(category.id);
                onDeleted(`Đã xóa "${category.name}"`);
              } catch (e) {
                toast.error(getErrorMessage(e));
              }
            }}
          />
        </div>
      </TableCell>
    </TableRow>
  );
}
