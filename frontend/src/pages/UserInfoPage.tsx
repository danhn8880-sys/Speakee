import { useNavigate } from 'react-router-dom';
import { useMutation } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { userApi, CreateUser } from '@/services/userService';
import { Helmet } from 'react-helmet-async';
import toast from 'react-hot-toast';
import { useAuth } from '@/contexts/AuthContext';

const LEVEL_OPTIONS = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];

// Schema validation giữ nguyên
const schema = z.object({
  fullname: z.string().min(1, 'Vui lòng nhập họ và tên'),
  job: z.string().min(1, 'Vui lòng nhập nghề nghiệp'),
  age: z.coerce.number().int().positive('Tuổi phải là số dương'),
  level: z.enum(LEVEL_OPTIONS as [string, ...string[]], {
    errorMap: () => ({ message: 'Vui lòng chọn trình độ của bạn' })
  }),
});

type FormValues = z.infer<typeof schema>;

export default function UserInfoPage() {
  const navigate = useNavigate();
  // Giữ nguyên logic lấy refetch từ context
  const { refetch } = useAuth();
  
  const { 
    register, 
    handleSubmit, 
    formState: { errors, isSubmitting } 
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      fullname: '',
      job: '',
      age: undefined,
      level: '',
    }
  });

  // Giữ nguyên logic mutation y hệt file gốc
  const { mutate, isPending } = useMutation({
    mutationFn: (payload: CreateUser) => userApi.createUser(payload),
    onSuccess: (data) => {
      console.log('data create user', data);
      if (data?.is_successful) {
        toast.success('Thêm thông tin tài khoản thành công!');
        refetch();
      }
    }
  });
  
  const onSubmit = (values: FormValues) => {
    // LOGIC GỐC: Không thêm trim(), không sửa đổi dữ liệu
    const payload: CreateUser = {
      fullname: values.fullname,
      job: values.job,
      age: Number(values.age),
      level: values.level,
      // Chỉ thay đổi dòng này vì bạn đã xóa UI nhập lý do
      goal: "", 
    };
    mutate(payload);
  };

  return (
    <>
      <Helmet>
        <title>Thông tin người dùng | AI English Learning App</title>
        <meta name="description" content="Nhập thông tin người dùng để cá nhân hóa trải nghiệm ứng dụng AI" />
        <meta name="keywords" content="thông tin người dùng, form, ứng dụng AI, học tiếng Anh" />
      </Helmet>

      {/* UI UPDATE: Căn giữa màn hình */}
      <div className="min-h-screen flex items-center justify-center p-4 bg-gray-50/30">
        <div className="w-full max-w-2xl bg-white border border-gray-100 shadow-md rounded-2xl p-8">
          <h1 className="mb-8 text-2xl font-semibold text-center text-gray-900">
            Speakee muốn hiểu thêm về bạn
          </h1>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
            {/* Họ và tên */}
            <div>
              <label htmlFor="fullname" className="block mb-2 text-sm font-medium text-gray-700">
                Họ và tên <span className="text-red-500">*</span>
              </label>
              <input
                id="fullname"
                type="text"
                placeholder="Nhập họ và tên của bạn"
                {...register('fullname')}
                className={`w-full px-4 py-2.5 border rounded-lg focus:outline-none focus:ring-2 transition-all ${
                  errors.fullname
                    ? 'border-red-500 focus:ring-red-500'
                    : 'border-orange-300 focus:ring-orange-500 focus:border-orange-500'
                }`}
              />
              {errors.fullname && (
                <p className="mt-1 text-sm text-red-600">{errors.fullname.message}</p>
              )}
            </div>

            {/* Nghề nghiệp */}
            <div>
              <label htmlFor="job" className="block mb-2 text-sm font-medium text-gray-700">
                Nghề nghiệp <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                id="job"
                placeholder="Nhập nghề nghiệp của bạn"
                {...register('job')}
                className={`w-full px-4 py-2.5 border rounded-lg focus:outline-none focus:ring-2 transition-all ${
                  errors.job
                    ? 'border-red-500 focus:ring-red-500'
                    : 'border-orange-300 focus:ring-orange-500 focus:border-orange-500'
                }`}
              />
              {errors.job && (
                <p className="mt-1 text-sm text-red-600">{errors.job.message}</p>
              )}
            </div>

            {/* UI UPDATE: Layout 2 cột cho gọn */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {/* Tuổi */}
              <div>
                <label htmlFor="age" className="block mb-2 text-sm font-medium text-gray-700">
                  Tuổi <span className="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  id="age"
                  placeholder="Nhập tuổi của bạn"
                  min="1"
                  className={`w-full px-4 py-2.5 border rounded-lg focus:outline-none focus:ring-2 transition-all ${
                    errors.age
                      ? 'border-red-500 focus:ring-red-500'
                      : 'border-orange-300 focus:ring-orange-500 focus:border-orange-500'
                  }`}
                  {...register('age')}
                />
                {errors.age && (
                  <p className="mt-1 text-sm text-red-600">{errors.age.message}</p>
                )}
              </div>

              {/* Trình độ */}
              <div>
                <label htmlFor="level" className="block mb-2 text-sm font-medium text-gray-700">
                  Trình độ <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <select
                    id="level"
                    {...register('level')}
                    className={`w-full px-4 py-2.5 border rounded-lg appearance-none focus:outline-none focus:ring-2 transition-all bg-white cursor-pointer ${
                      errors.level
                        ? 'border-red-500 focus:ring-red-500'
                        : 'border-orange-300 focus:ring-orange-500 focus:border-orange-500'
                    }`}
                  >
                    <option value="">Chọn trình độ của bạn</option>
                    {LEVEL_OPTIONS.map(level => (
                      <option key={level} value={level}>
                        {level}
                      </option>
                    ))}
                  </select>
                  
                  {/* UI UPDATE: Mũi tên custom xích qua trái (right-4) */}
                  <div className="absolute inset-y-0 right-4 flex items-center pointer-events-none text-gray-500">
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 9l-7 7-7-7" />
                    </svg>
                  </div>
                </div>
                
                {errors.level && (
                  <p className="mt-1 text-sm text-red-600">{errors.level.message}</p>
                )}
              </div>
            </div>

            {/* Nút gửi */}
            <div className="pt-4">
              <button
                type="submit"
                disabled={isPending || isSubmitting}
                className="w-full px-6 py-3 bg-gradient-to-r from-pink-500 to-orange-500 text-white font-semibold rounded-2xl hover:from-pink-600 hover:to-orange-600 transition-all shadow-md hover:shadow-lg transform hover:-translate-y-0.5 disabled:opacity-70 disabled:cursor-not-allowed"
              >
                {isPending || isSubmitting ? 'Đang gửi...' : 'Gửi thông tin'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </>
  );
}