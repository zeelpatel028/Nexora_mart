import React, { useState, useEffect } from 'react';
import { FullPageProductDetailSkeleton } from '../../../../components/skeletons/FullPageSkeletons';
import { Alert, ActivityIndicator, View } from 'react-native';
import { useNavigation, useRoute } from '@react-navigation/native';
import { useCommonProductForm } from '../../hooks/useCommonProductForm';
import {
  EditProductLayout,
  CommonBasicInfoSection,
  CommonPricingSection,
  CommonInventorySection,
  CommonUnitsSection,
} from '../../components/product-form';
import { PlasticSpecificationsSection } from '../../components';
import {
  PlasticSpecifications,
  PlasticProductFormData,
} from '../../utils/storeTypes';
import { validatePlasticProduct } from '../../utils/storeValidations';
import { plasticProductService } from '../../services/storeProductService';

export const PlasticEditProductScreen: React.FC = () => {
  const navigation = useNavigation<any>();
  const route = useRoute<any>();
  const productId = route.params?.productId || route.params?.id;

  const [isLoadingProduct, setIsLoadingProduct] = useState<boolean>(true);

  const {
    basicInfo,
    pricingInfo,
    inventoryInfo,
    unitInfo,
    errors,
    setErrors,
    categories,
    brands,
    units,
    updateBasicInfo,
    updatePricingInfo,
    updateInventoryInfo,
    updateUnitInfo,
    validateCommonForm,
    isSubmitting,
    setIsSubmitting,
  } = useCommonProductForm({ storeType: 'plastic' });

  const [specifications, setSpecifications] = useState<PlasticSpecifications>({
    plasticType: 'Polypropylene (PP)',
    materialGrade: '100% Virgin Grade',
    shape: 'Round',
    capacityUnit: 'L',
    foodGrade: false,
    recyclable: true,
    uvResistant: false,
  });

  useEffect(() => {
    if (!productId) {
      setIsLoadingProduct(false);
      return;
    }

    const fetchProduct = async () => {
      try {
        const res = await plasticProductService.getProductById(productId);
        if (res) {
          updateBasicInfo({
            productName: res.product_name,
            sku: res.sku,
            barcode: res.barcode,
            categoryId: res.category_id,
            brandId: res.brand_id,
            description: res.description,
            status: res.status || 'active',
          });

          updatePricingInfo({
            purchasePrice: String(res.purchase_price || ''),
            sellingPrice: String(res.selling_price || ''),
            mrp: String(res.mrp || ''),
            gstRate: res.tax_rate || 18,
            taxType: res.tax_type || 'inclusive',
            hsnCode: res.hsn_code || '3924',
          });

          updateInventoryInfo({
            openingStock: String(res.stock_quantity || 0),
            currentStock: String(res.stock_quantity || 0),
            minimumStock: String(res.min_stock_level || 5),
            reorderLevel: String(res.reorder_level || 10),
          });

          setSpecifications({
            plasticType: res.plastic_type || 'Polypropylene (PP)',
            materialGrade: res.material_grade || '100% Virgin Grade',
            color: res.color,
            shape: res.shape || 'Round',
            capacity: res.capacity,
            capacityUnit: res.capacity_unit || 'L',
            length: res.length,
            width: res.width,
            height: res.height,
            thickness: res.thickness,
            weight: res.weight,
            foodGrade: !!res.food_grade,
            recyclable: !!res.recyclable,
            uvResistant: !!res.uv_resistant,
          });
        }
      } catch (err) {
        console.warn('Failed to load plastic product:', err);
      } finally {
        setIsLoadingProduct(false);
      }
    };

    fetchProduct();
  }, [productId]);

  const handleUpdateProduct = async () => {
    const isCommonValid = validateCommonForm();
    const fullFormData: PlasticProductFormData = {
      basic: basicInfo,
      pricing: pricingInfo,
      inventory: inventoryInfo,
      units: unitInfo,
      specifications,
    };

    const storeValidation = validatePlasticProduct(fullFormData);
    if (!isCommonValid || !storeValidation.isValid) {
      setErrors((prev) => ({ ...prev, ...storeValidation.errors }));
      Alert.alert('Validation Error', 'Please check highlighted plastic specifications.');
      return;
    }

    try {
      setIsSubmitting(true);
      await plasticProductService.updateProduct(productId, fullFormData);
      Alert.alert('Success', 'Plastic product updated successfully!', [
        { text: 'OK', onPress: () => navigation.goBack() },
      ]);
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || 'Failed to update plastic product.';
      Alert.alert('Update Failed', String(msg));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async () => {
    try {
      setIsSubmitting(true);
      await plasticProductService.deleteProduct(productId);
      Alert.alert('Deleted', 'Plastic product removed.', [
        { text: 'OK', onPress: () => navigation.goBack() },
      ]);
    } catch (err: any) {
      Alert.alert('Delete Failed', String(err?.message || 'Could not delete product.'));
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoadingProduct) {
    return (
      <View style={{ flex: 1 }}>
        <FullPageProductDetailSkeleton />
      </View>
    );
  }

  return (
    <EditProductLayout
      storeType="plastic"
      productName={basicInfo.productName}
      sku={basicInfo.sku}
      isLoading={isSubmitting}
      onBack={() => navigation.goBack()}
      onUpdate={handleUpdateProduct}
      onDelete={handleDelete}
    >
      <CommonBasicInfoSection
        data={basicInfo}
        onChange={updateBasicInfo}
        categories={categories}
        brands={brands}
        errors={errors}
        skuPrefix="PLAS"
      />

      <PlasticSpecificationsSection
        specifications={specifications}
        onChange={(up) => setSpecifications((p) => ({ ...p, ...up }))}
        errors={errors}
      />

      <CommonPricingSection
        data={pricingInfo}
        onChange={updatePricingInfo}
        errors={errors}
      />

      <CommonInventorySection
        data={inventoryInfo}
        onChange={updateInventoryInfo}
        errors={errors}
      />

      <CommonUnitsSection
        data={unitInfo}
        onChange={updateUnitInfo}
        units={units}
        errors={errors}
      />
    </EditProductLayout>
  );
};

export default PlasticEditProductScreen;
