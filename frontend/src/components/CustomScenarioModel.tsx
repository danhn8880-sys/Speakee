import { useState, FormEvent, useRef } from "react";
import { X, Plus, Upload, Image as ImageIcon } from "lucide-react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { scenarioApi } from "@/services/scenarioService";
import toast from "react-hot-toast";

interface ChecklistItem {
    id: string;
    text: string;
}

interface FormData {
    titleScenario: string;
    aiRole: string;
    userRole: string;
    extraInformation: string;
    checklist: ChecklistItem[];
    image: File | null;
}

interface FormErrors {
    titleScenario?: string;
    aiRole?: string;
    userRole?: string;
    extraInformation?: string;
    image?: string;
}

const INITIAL_FORM_DATA: FormData = {
    titleScenario: "",
    aiRole: "",
    userRole: "",
    extraInformation: "",
    checklist: [
        { id: "1", text: "" },
        { id: "2", text: "" },
    ],
    image: null,
};

const SCENARIO_SUGGESTIONS = [
    "Luyện tập hội thoại hàng ngày với bạn AI",
    "Chuẩn bị cho kỳ thi tiếng Anh (B1/C1) với gia sư AI",
    "Thực hành phỏng vấn xin việc bằng tiếng Anh",
    "Thuyết trình về một chủ đề học thuật",
];

import {
    Dialog,
    DialogClose,
    DialogContent,
    DialogDescription,
    DialogFooter,
    DialogHeader,
    DialogTitle,
    DialogTrigger,
} from "@/components/ui/dialog";

import { PlusIcon } from "@heroicons/react/24/outline";

export default function CustomScenarioPage() {
    const queryClient = useQueryClient();
    const fileInputRef = useRef<HTMLInputElement>(null);
    const [formData, setFormData] = useState<FormData>(INITIAL_FORM_DATA);
    const [errors, setErrors] = useState<FormErrors>({});
    const [touched, setTouched] = useState<Set<string>>(new Set());
    const [imagePreview, setImagePreview] = useState<string | null>(null);
    const [isOpen, setIsOpen] = useState(false);

    // Create scenario mutation
    const createMutation = useMutation({
        mutationFn: async (data: FormData) => {
            const formDataToSend = new FormData();

            if (data.image) {
                formDataToSend.append("image", data.image);
            }
            formDataToSend.append("title", data.titleScenario);
            formDataToSend.append("ai_role", data.aiRole);
            formDataToSend.append("user_role", data.userRole);
            if (data.extraInformation) {
                formDataToSend.append("extra_description", data.extraInformation);
            }

            // Filter non-empty checklist items and send as expected_result
            // FastAPI expects each item as a separate form field with the same name
            const expectedResult = data.checklist
                .filter(item => item.text.trim())
                .map(item => item.text.trim());

            // Send each item as a separate form field
            expectedResult.forEach(item => {
                formDataToSend.append("expected_result", item);
            });

            return scenarioApi.create(formDataToSend);
        },
        onSuccess: () => {
            toast.success("Kịch bản đã được tạo thành công!");
            queryClient.invalidateQueries({ queryKey: ["scenarios"] });
            handleReset();
            setIsOpen(false);
        },
        onError: (error: Error) => {
            toast.error(`Lỗi: ${error.message}`);
        },
    });

    const validateField = (
        field: string,
        value: string | ChecklistItem[] | File | null
    ): string | undefined => {
        switch (field) {
            case "titleScenario":
                if (
                    !value ||
                    (typeof value === "string" && value.trim().length === 0)
                ) {
                    return "Tiêu đề là bắt buộc";
                }
                if (typeof value === "string" && value.trim().length < 5) {
                    return "Tiêu đề phải có ít nhất 5 ký tự";
                }
                if (typeof value === "string" && value.trim().length > 100) {
                    return "Tiêu đề không được vượt quá 100 ký tự";
                }
                break;

            case "aiRole":
                if (
                    !value ||
                    (typeof value === "string" && value.trim().length === 0)
                ) {
                    return "Vai trò của AI là bắt buộc";
                }
                if (typeof value === "string" && value.trim().length < 3) {
                    return "Vai trò của AI phải có ít nhất 3 ký tự";
                }
                if (typeof value === "string" && value.trim().length > 50) {
                    return "Vai trò của AI không được vượt quá 50 ký tự";
                }
                break;

            case "userRole":
                if (
                    !value ||
                    (typeof value === "string" && value.trim().length === 0)
                ) {
                    return "Vai trò của bạn là bắt buộc";
                }
                if (typeof value === "string" && value.trim().length < 3) {
                    return "Vai trò của bạn phải có ít nhất 3 ký tự";
                }
                if (typeof value === "string" && value.trim().length > 50) {
                    return "Vai trò của bạn không được vượt quá 50 ký tự";
                }
                break;

            case "extraInformation":
                if (typeof value === "string" && value.trim().length > 500) {
                    return "Thông tin bổ sung không được vượt quá 500 ký tự";
                }
                break;

            case "image":
                // Image is now optional
                break;
        }
        return undefined;
    };

    const validateForm = (): boolean => {
        const newErrors: FormErrors = {};

        const titleError = validateField(
            "titleScenario",
            formData.titleScenario
        );
        if (titleError) newErrors.titleScenario = titleError;

        const aiRoleError = validateField("aiRole", formData.aiRole);
        if (aiRoleError) newErrors.aiRole = aiRoleError;

        const userRoleError = validateField("userRole", formData.userRole);
        if (userRoleError) newErrors.userRole = userRoleError;

        const extraInfoError = validateField(
            "extraInformation",
            formData.extraInformation
        );
        if (extraInfoError) newErrors.extraInformation = extraInfoError;

        const imageError = validateField("image", formData.image);
        if (imageError) newErrors.image = imageError;

        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };

    const handleInputChange = (
        field: keyof Omit<FormData, "checklist" | "image">,
        value: string
    ) => {
        setFormData((prev) => ({ ...prev, [field]: value }));

        if (touched.has(field)) {
            const error = validateField(field, value);
            setErrors((prev) => ({
                ...prev,
                [field]: error,
            }));
        }
    };

    const handleBlur = (field: keyof Omit<FormData, "checklist" | "image">) => {
        setTouched((prev) => new Set(prev).add(field));
        const error = validateField(field, formData[field]);
        setErrors((prev) => ({
            ...prev,
            [field]: error,
        }));
    };

    const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (file) {
            // Validate file type
            if (!file.type.startsWith("image/")) {
                setErrors((prev) => ({ ...prev, image: "Vui lòng chọn file hình ảnh" }));
                return;
            }
            // Validate file size (max 5MB)
            if (file.size > 5 * 1024 * 1024) {
                setErrors((prev) => ({ ...prev, image: "Hình ảnh không được vượt quá 5MB" }));
                return;
            }

            setFormData((prev) => ({ ...prev, image: file }));
            setErrors((prev) => ({ ...prev, image: undefined }));

            // Create preview
            const reader = new FileReader();
            reader.onloadend = () => {
                setImagePreview(reader.result as string);
            };
            reader.readAsDataURL(file);
        }
    };

    const handleRemoveImage = () => {
        setFormData((prev) => ({ ...prev, image: null }));
        setImagePreview(null);
        if (fileInputRef.current) {
            fileInputRef.current.value = "";
        }
    };

    const handleChecklistChange = (id: string, value: string) => {
        setFormData((prev) => ({
            ...prev,
            checklist: prev.checklist.map((item) =>
                item.id === id ? { ...item, text: value } : item
            ),
        }));
    };

    const addChecklistItem = () => {
        if (formData.checklist.length < 4) {
            setFormData((prev) => ({
                ...prev,
                checklist: [
                    ...prev.checklist,
                    { id: Date.now().toString(), text: "" },
                ],
            }));
        }
    };

    const removeChecklistItem = (id: string) => {
        setFormData((prev) => ({
            ...prev,
            checklist: prev.checklist.filter((item) => item.id !== id),
        }));
    };

    const handleReset = () => {
        setFormData(INITIAL_FORM_DATA);
        setErrors({});
        setTouched(new Set());
        setImagePreview(null);
        if (fileInputRef.current) {
            fileInputRef.current.value = "";
        }
    };

    const handleSubmit = (e: FormEvent) => {
        e.preventDefault();

        setTouched(
            new Set(["titleScenario", "aiRole", "userRole", "extraInformation", "image"])
        );

        if (validateForm()) {
            createMutation.mutate(formData);
        }
    };

    return (
        <Dialog open={isOpen} onOpenChange={setIsOpen}>
            <DialogTrigger asChild>
                <button className="flex items-center justify-center w-full max-w-xs gap-2 py-3 px-3 mt-6 font-semibold text-white transition-all duration-300 rounded-lg shadow-md bg-gradient-to-r from-orange-500 to-pink-500 hover:from-orange-600 hover:to-pink-600 hover:shadow-lg">
                    <PlusIcon className="w-5 h-5" />
                    Tạo kịch bản
                </button>
            </DialogTrigger>
            <DialogContent className="w-[95vw] max-w-[500px] lg:max-w-[1000px] max-h-[90vh] flex flex-col p-0 overflow-hidden">
                <form
                    onSubmit={handleSubmit}
                    noValidate
                    className="flex flex-col h-full min-h-0"
                >
                    <DialogHeader className="flex-shrink-0 px-6 pt-6 pb-4">
                        <DialogTitle>Tạo Kịch Bản Tùy Chỉnh</DialogTitle>
                        <DialogDescription>
                            Điền thông tin để tạo kịch bản luyện tập tiếng Anh của bạn.
                        </DialogDescription>
                    </DialogHeader>
                    <div className="flex-1 min-h-0 px-6 overflow-y-auto">
                        <div className="pb-4">
                            <div className="p-4 bg-white border border-gray-100 shadow-md rounded-xl sm:p-6">

                                {/* Image Upload */}
                                <div className="mb-6">
                                    <label className="block mb-2 text-sm font-medium text-gray-700">
                                        Hình ảnh kịch bản (Không bắt buộc)
                                    </label>

                                    {imagePreview ? (
                                        <div className="relative w-full h-40 overflow-hidden border border-gray-200 rounded-lg">
                                            <img
                                                src={imagePreview}
                                                alt="Preview"
                                                className="object-cover w-full h-full"
                                            />
                                            <button
                                                type="button"
                                                onClick={handleRemoveImage}
                                                className="absolute p-1 text-white bg-red-500 rounded-full top-2 right-2 hover:bg-red-600"
                                            >
                                                <X size={16} />
                                            </button>
                                        </div>
                                    ) : (
                                        <div
                                            onClick={() => fileInputRef.current?.click()}
                                            className={`flex flex-col items-center justify-center w-full h-40 border-2 border-dashed rounded-lg cursor-pointer transition-colors
                                                ${errors.image && touched.has("image")
                                                    ? "border-red-300 bg-red-50 hover:bg-red-100"
                                                    : "border-gray-300 bg-gray-50 hover:bg-gray-100"
                                                }`}
                                        >
                                            <div className="flex flex-col items-center gap-2 text-gray-500">
                                                <div className="p-3 bg-white rounded-full shadow-sm">
                                                    <ImageIcon size={24} className="text-orange-500" />
                                                </div>
                                                <div className="text-sm font-medium">Nhấn để tải ảnh lên</div>
                                                <div className="text-xs text-gray-400">PNG, JPG tối đa 5MB</div>
                                            </div>
                                        </div>
                                    )}

                                    <input
                                        ref={fileInputRef}
                                        type="file"
                                        accept="image/*"
                                        onChange={handleImageChange}
                                        className="hidden"
                                    />

                                    {errors.image && touched.has("image") && (
                                        <p className="mt-2 text-xs text-red-500">{errors.image}</p>
                                    )}
                                </div>

                                {/* Title Scenario */}
                                <div className="mb-6">
                                    <label
                                        htmlFor="titleScenario"
                                        className="block mb-2 text-sm font-medium text-gray-700"
                                    >
                                        Tiêu đề kịch bản{" "}
                                        <span className="text-red-500">*</span>
                                    </label>
                                    <input
                                        type="text"
                                        id="titleScenario"
                                        list="scenario-suggestions"
                                        value={formData.titleScenario}
                                        onChange={(e) =>
                                            handleInputChange("titleScenario", e.target.value)
                                        }
                                        onBlur={() => handleBlur("titleScenario")}
                                        placeholder="Chọn hoặc nhập tiêu đề kịch bản..."
                                        className={`w-full px-4 py-2.5 border rounded-lg focus:outline-none focus:ring-2 transition-all ${errors.titleScenario && touched.has("titleScenario")
                                                ? "border-red-500 focus:ring-red-500"
                                                : "border-orange-300 focus:ring-orange-500 focus:border-orange-500"
                                            }`}
                                    />
                                    <datalist id="scenario-suggestions">
                                        {SCENARIO_SUGGESTIONS.map((suggestion) => (
                                            <option key={suggestion} value={suggestion} />
                                        ))}
                                    </datalist>

                                    {errors.titleScenario && touched.has("titleScenario") ? (
                                        <p className="mt-2 text-xs text-red-500">
                                            {errors.titleScenario}
                                        </p>
                                    ) : (
                                        <p className="mt-2 text-xs text-gray-500">
                                            Chọn một gợi ý hoặc tự nhập tiêu đề của bạn (5-100 ký tự).
                                        </p>
                                    )}
                                </div>

                                {/* AI Role */}
                                <div className="mb-6">
                                    <label
                                        htmlFor="aiRole"
                                        className="block mb-2 text-sm font-medium text-gray-700"
                                    >
                                        Vai trò của AI{" "}
                                        <span className="text-red-500">*</span>
                                    </label>
                                    <input
                                        type="text"
                                        id="aiRole"
                                        value={formData.aiRole}
                                        onChange={(e) =>
                                            handleInputChange("aiRole", e.target.value)
                                        }
                                        onBlur={() => handleBlur("aiRole")}
                                        placeholder="VD: Tư vấn viên hướng nghiệp chuyên nghiệp"
                                        className={`w-full px-4 py-2.5 border rounded-lg focus:outline-none focus:ring-2 transition-all ${errors.aiRole && touched.has("aiRole")
                                                ? "border-red-500 focus:ring-red-500"
                                                : "border-orange-300 focus:ring-orange-500 focus:border-orange-500"
                                            }`}
                                    />
                                    {errors.aiRole && touched.has("aiRole") ? (
                                        <p className="mt-1 text-xs text-red-500">{errors.aiRole}</p>
                                    ) : (
                                        <p className="mt-1 text-xs text-gray-500">3-50 ký tự</p>
                                    )}
                                </div>

                                {/* User Role */}
                                <div className="mb-6">
                                    <label
                                        htmlFor="userRole"
                                        className="block mb-2 text-sm font-medium text-gray-700"
                                    >
                                        Vai trò của bạn{" "}
                                        <span className="text-red-500">*</span>
                                    </label>
                                    <input
                                        type="text"
                                        id="userRole"
                                        value={formData.userRole}
                                        onChange={(e) =>
                                            handleInputChange("userRole", e.target.value)
                                        }
                                        onBlur={() => handleBlur("userRole")}
                                        placeholder="VD: Sinh viên mới tốt nghiệp"
                                        className={`w-full px-4 py-2.5 border rounded-lg focus:outline-none focus:ring-2 transition-all ${errors.userRole && touched.has("userRole")
                                                ? "border-red-500 focus:ring-red-500"
                                                : "border-orange-300 focus:ring-orange-500 focus:border-orange-500"
                                            }`}
                                    />
                                    {errors.userRole && touched.has("userRole") ? (
                                        <p className="mt-1 text-xs text-red-500">{errors.userRole}</p>
                                    ) : (
                                        <p className="mt-1 text-xs text-gray-500">3-50 ký tự</p>
                                    )}
                                </div>

                                {/* Extra Information */}
                                <div className="mb-6">
                                    <label
                                        htmlFor="extraInformation"
                                        className="block mb-2 text-sm font-medium text-gray-700"
                                    >
                                        Thông tin bổ sung (bối cảnh)
                                    </label>
                                    <textarea
                                        id="extraInformation"
                                        value={formData.extraInformation}
                                        onChange={(e) =>
                                            handleInputChange("extraInformation", e.target.value)
                                        }
                                        onBlur={() => handleBlur("extraInformation")}
                                        placeholder="Thêm bất kỳ bối cảnh hoặc chi tiết bổ sung nào..."
                                        rows={4}
                                        className={`w-full px-4 py-2.5 border rounded-lg focus:outline-none focus:ring-2 transition-all resize-none ${errors.extraInformation && touched.has("extraInformation")
                                                ? "border-red-500 focus:ring-red-500"
                                                : "border-orange-300 focus:ring-orange-500 focus:border-orange-500"
                                            }`}
                                    />
                                    {errors.extraInformation && touched.has("extraInformation") && (
                                        <p className="mt-1 text-xs text-red-500">
                                            {errors.extraInformation}
                                        </p>
                                    )}
                                    <div className="flex items-center justify-between mt-1">
                                        <p className="text-xs text-gray-500">Tối đa 500 ký tự</p>
                                        <p className="text-xs text-gray-500">
                                            {formData.extraInformation.length}/500
                                        </p>
                                    </div>
                                </div>

                                {/* Checklist Expectation */}
                                <div className="mb-6">
                                    <div className="flex items-center justify-between mb-3">
                                        <label className="block text-sm font-medium text-gray-700">
                                            Mục tiêu cần đạt
                                        </label>
                                        <span className="text-xs text-gray-500">
                                            {formData.checklist.length}/4 mục
                                        </span>
                                    </div>
                                    <div className="space-y-3">
                                        {formData.checklist.map((item, index) => (
                                            <div key={item.id} className="flex items-center gap-2">
                                                <input
                                                    type="text"
                                                    value={item.text}
                                                    onChange={(e) =>
                                                        handleChecklistChange(item.id, e.target.value)
                                                    }
                                                    placeholder={`Mục tiêu ${index + 1}`}
                                                    className="flex-1 px-4 py-2.5 border border-orange-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 focus:border-orange-500 transition-all"
                                                />
                                                {formData.checklist.length > 1 && (
                                                    <button
                                                        type="button"
                                                        onClick={() => removeChecklistItem(item.id)}
                                                        className="p-2 text-gray-400 transition-colors hover:text-red-500"
                                                        aria-label="Xóa mục"
                                                    >
                                                        <X size={18} />
                                                    </button>
                                                )}
                                            </div>
                                        ))}
                                    </div>
                                    {formData.checklist.length < 4 && (
                                        <button
                                            type="button"
                                            onClick={addChecklistItem}
                                            className="flex items-center gap-2 px-4 py-2 mt-3 text-sm text-gray-600 transition-colors border border-gray-300 rounded-lg hover:text-gray-900 hover:border-gray-400"
                                        >
                                            <Plus size={16} />
                                            Thêm mục tiêu
                                        </button>
                                    )}
                                </div>
                            </div>
                        </div>
                    </div>
                    <DialogFooter className="flex-shrink-0 px-6 pt-4 pb-6 border-t bg-gray-50">
                        <DialogClose asChild>
                            <button
                                type="button"
                                onClick={handleReset}
                                className="hidden sm:flex items-center gap-2 px-4 sm:px-6 py-2.5 text-sm sm:text-base text-gray-700 bg-gray-100 hover:bg-gray-200 font-medium rounded-xl transition-colors text-center"
                            >
                                Hủy bỏ
                            </button>
                        </DialogClose>
                        <button
                            type="submit"
                            disabled={createMutation.isPending}
                            className={`px-6 sm:px-8 py-2.5 sm:py-3 text-sm sm:text-base bg-gradient-to-r from-pink-500 to-orange-500 text-white font-medium rounded-xl sm:rounded-2xl shadow-md hover:shadow-lg hover:from-pink-600 hover:to-orange-600 transition-all transform hover:-translate-y-0.5
                                ${createMutation.isPending ? "opacity-50 cursor-not-allowed" : ""}`}
                        >
                            {createMutation.isPending ? (
                                <span className="flex items-center gap-2">
                                    <div className="w-4 h-4 border-2 border-white rounded-full animate-spin border-t-transparent"></div>
                                    Đang tạo...
                                </span>
                            ) : (
                                "Tạo kịch bản"
                            )}
                        </button>
                    </DialogFooter>
                </form>
            </DialogContent>
        </Dialog>
    );
}
